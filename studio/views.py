from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from catalog.models import MaterialFinish
from inspiration.models import RoomType, Style

from . import services
from .forms import BriefForm, UploadForm
from .models import PALETTES, DesignSession


def landing(request):
    sessions = request.user.design_sessions.all()[:6] if request.user.is_authenticated else []
    return render(request, "studio/landing.html", {
        "sessions": sessions, "generation_available": services.generation_available(),
        "rooms": RoomType.choices, "styles": Style.choices,
    })


@login_required
def new(request):
    initial = {k: request.GET[k] for k in ("room_type", "style") if request.GET.get(k)}
    form = UploadForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        session = form.save(commit=False)
        session.user = request.user
        session.save()
        return redirect(f"/studio/{session.pk}")
    return render(request, "studio/new.html", {"form": form, "steps": DesignSession.STEPS,
                                               "generation_available": services.generation_available()})


def _own(request, session_id):
    session = get_object_or_404(DesignSession, pk=session_id, user=request.user)
    session.mark_stale_if_needed()
    return session


@login_required
def detail(request, session_id):
    session = _own(request, session_id)
    form = BriefForm(request.POST or None, instance=session)
    if request.method == "POST" and form.is_valid():
        form.save()
        if request.POST.get("action") == "generate":
            return generate(request, session_id)
        messages.success(request, "Design saved. You can come back to it from your dashboard.")
        return redirect(f"/studio/{session.pk}")
    return render(request, "studio/detail.html", {
        "session": session, "form": form, "palettes": PALETTES, "steps": DesignSession.STEPS,
        "finish_colors": {str(pk): c for pk, c in MaterialFinish.objects.values_list("pk", "base_color")},
        "generation_available": services.generation_available(),
    })


@login_required
@require_POST
@ratelimit(key="user", rate="10/h", block=True)
def generate(request, session_id):
    session = _own(request, session_id)
    if not services.generation_available():
        messages.error(request, "AI generation isn't connected in this environment, so nothing was generated.")
    elif not session.is_ready:
        messages.error(request, "Choose a room type and style before generating.")
    elif session.status == DesignSession.Status.PROCESSING:
        messages.info(request, "This design is already being generated.")
    else:
        services.start_generation(session)
    return redirect(f"/studio/{session.pk}#result")


@login_required
def status(request, session_id):
    session = _own(request, session_id)
    return render(request, "studio/_result.html",
                  {"session": session, "generation_available": services.generation_available()})


@login_required
def media(request, session_id, kind):
    """Private uploads/results, served only to their owner."""
    session = _own(request, session_id)
    field = {"photo": session.room_photo, "result": session.result_image}.get(kind)
    if not field:
        raise Http404
    response = FileResponse(field.open("rb"))
    response["Cache-Control"] = "private, max-age=3600"
    return response


@login_required
@require_POST
def delete(request, session_id):
    session = _own(request, session_id)
    for f in (session.room_photo, session.result_image):
        if f:
            f.delete(save=False)
    session.delete()
    messages.success(request, "Design deleted.")
    return redirect("/studio")
