import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm, SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.contrib.sessions.models import Session
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.http import require_GET, require_POST
from django_ratelimit.decorators import ratelimit

from search.models import UserFavorite

from .forms import AddressForm, LoginForm, PreferencesForm, ProfileForm, RegisterForm
from .models import Address, Preferences, User
from .utils import safe_next

log = logging.getLogger(__name__)


def rate_limited(request, exception=None):
    return render(request, "429.html", status=429)


@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({"status": "ok", "database": "ok"})
    except Exception:  # noqa: BLE001 - health must report, never raise
        log.exception("Health check failed")
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)


def _auth_page(request, login_form=None, register_form=None, tab="signin", status=200):
    return render(request, "accounts/login.html", {
        "login_form": login_form or LoginForm(),
        "register_form": register_form or RegisterForm(),
        "tab": tab,
        "next": safe_next(request, ""),
    }, status=status)


@ratelimit(key="ip", rate="20/15m", method="POST", block=True)
def login_view(request):
    if request.user.is_authenticated:
        return redirect(safe_next(request))
    if request.method == "POST":
        form = LoginForm(request.POST, request=request)
        if form.is_valid():
            login(request, form.user)
            return redirect(safe_next(request))
        return _auth_page(request, login_form=form, status=400)
    return _auth_page(request, tab=request.GET.get("tab", "signin"))


@ratelimit(key="ip", rate="20/15m", method="POST", block=True)
def register_view(request):
    if request.user.is_authenticated:
        return redirect(safe_next(request))
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, f"Welcome to HOUSEMAX, {user.first_name}!")
            return redirect(safe_next(request))
        return _auth_page(request, register_form=form, tab="signup", status=400)
    return _auth_page(request, tab="signup")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("/")


@login_required
@require_POST
def logout_all_view(request):
    """Sign the user out on every device by deleting all of their sessions."""
    user_id = str(request.user.pk)
    for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator():
        if session.get_decoded().get("_auth_user_id") == user_id:
            session.delete()
    logout(request)
    messages.success(request, "You have been signed out on all devices.")
    return redirect("/auth/login")


@ratelimit(key="ip", rate="5/15m", method="POST", block=True)
def forgot_password(request):
    form = PasswordResetForm(request.POST or None)
    for field in form.fields.values():
        field.widget.attrs["class"] = "input"
    if request.method == "POST" and form.is_valid():
        form.save(
            request=request,
            domain_override=request.get_host(),
            use_https=request.is_secure(),
            email_template_name="accounts/emails/password_reset.txt",
            subject_template_name="accounts/emails/password_reset_subject.txt",
            from_email=settings.DEFAULT_FROM_EMAIL,
        )
        # Same response whether or not the account exists, so emails can't be enumerated.
        return render(request, "accounts/password_reset.html", {"sent": True})
    return render(request, "accounts/password_reset.html", {"form": form})


@ratelimit(key="ip", rate="10/15m", method="POST", block=True)
def reset_password(request, uidb64, token):
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None
    if user is None or not default_token_generator.check_token(user, token):
        return render(request, "accounts/password_reset.html", {"invalid": True}, status=400)
    form = SetPasswordForm(user, request.POST or None)
    for field in form.fields.values():
        field.widget.attrs["class"] = "input"
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Password updated. Please sign in.")
        return redirect("/auth/login")
    return render(request, "accounts/password_reset.html", {"form": form, "setting": True})


@login_required
def profile(request):
    # Bind forms to a fresh copy so failed validation never mutates request.user (navbar etc.).
    user = User.objects.get(pk=request.user.pk)
    prefs, _ = Preferences.objects.get_or_create(user=user)
    action = request.POST.get("action")
    profile_form = ProfileForm(request.POST if action == "profile" else None, instance=user)
    prefs_form = PreferencesForm(request.POST if action == "preferences" else None, instance=prefs)
    password_form = PasswordChangeForm(user, request.POST if action == "password" else None)
    for field in password_form.fields.values():
        field.widget.attrs["class"] = "input"
        field.widget.attrs.pop("autofocus", None)

    if request.method == "POST":
        form = {"profile": profile_form, "preferences": prefs_form, "password": password_form}.get(action)
        if form is not None and form.is_valid():
            form.save()
            if action == "password":
                update_session_auth_hash(request, form.user)
            messages.success(request, {"profile": "Profile updated.", "preferences": "Preferences saved.",
                                       "password": "Password changed."}[action])
            return redirect("/profile")

    return render(request, "accounts/profile.html", {
        "profile_form": profile_form,
        "prefs_form": prefs_form,
        "password_form": password_form,
        "address_form": AddressForm(),
        "addresses": user.addresses.all(),
        "favorites": UserFavorite.objects.filter(user=user).select_related("product")[:12],
        "recent_orders": user.orders.all()[:3],
    })


@login_required
def address_form(request, address_id=None):
    address = get_object_or_404(Address, pk=address_id, user=request.user) if address_id else None
    form = AddressForm(request.POST or None, instance=address)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.user = request.user
        if not request.user.addresses.exists():
            obj.is_default = True
        obj.save()
        messages.success(request, "Address saved.")
        return redirect(safe_next(request, "/profile#addresses"))
    return render(request, "accounts/address_form.html", {"form": form, "address": address,
                                                          "next": safe_next(request, "")})


@login_required
@require_POST
def address_delete(request, address_id):
    address = get_object_or_404(Address, pk=address_id, user=request.user)
    was_default = address.is_default
    address.delete()
    if was_default and (first := request.user.addresses.first()):
        first.is_default = True
        first.save()
    messages.success(request, "Address removed.")
    return redirect("/profile#addresses")


@login_required
def dashboard(request):
    """Everything the signed-in user has saved, scoped to request.user."""
    from consultations.models import DesignConsultation, Enquiry
    from inspiration.models import Project, SavedDesign
    from inspiration.views import RECENT_KEY

    user = request.user
    recent_slugs = request.session.get(RECENT_KEY, [])
    recent = sorted(Project.objects.filter(slug__in=recent_slugs).prefetch_related("images"),
                    key=lambda p: recent_slugs.index(p.slug))
    return render(request, "accounts/dashboard.html", {
        "sessions": user.design_sessions.all()[:6],
        "session_count": user.design_sessions.count(),
        "saved_designs": SavedDesign.objects.filter(user=user).select_related("image__project")[:8],
        "plans": user.plans.all()[:6],
        "favorites": UserFavorite.objects.filter(user=user).select_related("product")[:8],
        "recent_projects": recent[:4],
        "orders": user.orders.all()[:4],
        "requests": [*Enquiry.objects.filter(user=user)[:5], *DesignConsultation.objects.filter(user=user)[:5]],
    })
