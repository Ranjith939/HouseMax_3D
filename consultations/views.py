from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit

from .forms import ConsultationForm


@require_http_methods(["GET", "POST"])
@ratelimit(key="ip", rate="5/h", method="POST", block=True)
def submit(request):
    """Consultation form, rendered inside the home-page dialog via HTMX (or standalone)."""
    initial = {}
    if request.user.is_authenticated:
        initial = {"name": request.user.get_full_name(), "email": request.user.email, "phone": request.user.phone}
    form = ConsultationForm(request.POST or None, initial=initial)
    if request.method == "POST":
        if form.is_spam():
            return render(request, "consultations/_thanks.html")
        if form.is_valid():
            consultation = form.save(commit=False)
            consultation.user = request.user if request.user.is_authenticated else None
            consultation.save()
            return render(request, "consultations/_thanks.html")
        status = 422
    else:
        status = 200
    template = "consultations/_form.html" if request.headers.get("HX-Request") else "consultations/form.html"
    return render(request, template, {"form": form}, status=status)
