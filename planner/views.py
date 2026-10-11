import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import SavedPlan

MAX_PLAN_BYTES = 5 * 1024 * 1024


def index(request):
    plans = request.user.plans.all()[:20] if request.user.is_authenticated else []
    return render(request, "planner/index.html", {"plans": plans})


def viewer(request):
    plan_url = ""
    if plan_id := request.GET.get("plan"):
        if request.user.is_authenticated:
            plan = get_object_or_404(SavedPlan, pk=plan_id, user=request.user)
            plan_url = f"/planner/plans/{plan.pk}.json"
    return render(request, "planner/viewer.html", {"plan_url": plan_url})


@login_required
@require_POST
def save_plan(request):
    """Save a plan exported from the planner (the .json file from its toolbar) to the account."""
    upload = request.FILES.get("plan")
    name = (request.POST.get("name") or "").strip()[:120]
    if upload is None or upload.size > MAX_PLAN_BYTES:
        messages.error(request, "Choose a plan file under 5 MB.")
        return redirect("/planner")
    try:
        data = json.loads(upload.read())
    except (UnicodeDecodeError, json.JSONDecodeError):
        messages.error(request, "That file is not a valid plan.")
        return redirect("/planner")
    plan = SavedPlan.objects.create(user=request.user, name=name or upload.name.rsplit(".", 1)[0], data=data)
    messages.success(request, f"Saved “{plan.name}”.")
    return redirect("/planner")


@login_required
def plan_json(request, plan_id):
    plan = get_object_or_404(SavedPlan, pk=plan_id, user=request.user)
    return JsonResponse(plan.data, safe=False)


@login_required
@require_POST
def delete_plan(request, plan_id):
    get_object_or_404(SavedPlan, pk=plan_id, user=request.user).delete()
    messages.success(request, "Plan deleted.")
    return redirect("/planner")
