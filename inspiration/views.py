from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from accounts.utils import hx_trigger, is_htmx, login_required_htmx

from .models import Project, ProjectImage, RoomType, SavedDesign, Style

SORTS = {"featured": ("-featured", "project__sort_order", "sort_order"), "az": ("title",),
         "project": ("project__sort_order", "sort_order")}
RECENT_KEY = "recent_projects"


def saved_ids(user):
    if not user.is_authenticated:
        return set()
    return set(SavedDesign.objects.filter(user=user).values_list("image_id", flat=True))


def gallery(request):
    images = ProjectImage.objects.select_related("project").filter(is_before=False)
    room = request.GET.get("room", "")
    style = request.GET.get("style", "")
    kind = request.GET.get("kind", "")
    q = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "featured")
    if room in RoomType.values:
        images = images.filter(room_type=room)
    if style in Style.values:
        images = images.filter(project__style=style)
    if kind in Project.Kind.values:
        images = images.filter(project__kind=kind)
    if q:
        images = images.filter(
            Q(title__icontains=q) | Q(alt__icontains=q) | Q(materials_note__icontains=q) | Q(mood__icontains=q)
            | Q(project__title__icontains=q) | Q(project__summary__icontains=q)
            | Q(project__finishes__name__icontains=q)
        ).distinct()
    images = images.order_by(*SORTS.get(sort, SORTS["featured"]))
    context = {
        "images": images, "room": room, "style": style, "kind": kind, "q": q, "sort": sort,
        "rooms": RoomType.choices, "styles": Style.choices, "kinds": Project.Kind.choices,
        "saved_ids": saved_ids(request.user),
    }
    if is_htmx(request) and request.headers.get("HX-Target") == "gallery-results":
        return render(request, "inspiration/_gallery_results.html", context)
    return render(request, "inspiration/gallery.html", context)


@login_required_htmx
@require_POST
def toggle_saved(request, image_id):
    image = get_object_or_404(ProjectImage, pk=image_id)
    saved, created = SavedDesign.objects.get_or_create(user=request.user, image=image)
    if not created:
        saved.delete()
    response = render(request, "inspiration/_save_button.html", {"image": image, "is_saved": created})
    return hx_trigger(response, toast="Saved to your dashboard" if created else "Removed from saved designs")


def projects(request):
    items = Project.objects.prefetch_related("images")
    style = request.GET.get("style", "")
    if style in Style.values:
        items = items.filter(style=style)
    return render(request, "inspiration/projects.html", {"projects": items, "style": style, "styles": Style.choices})


def project_detail(request, slug):
    project = get_object_or_404(Project.objects.prefetch_related("images", "finishes"), slug=slug)
    recent = [s for s in request.session.get(RECENT_KEY, []) if s != slug]
    request.session[RECENT_KEY] = [slug, *recent][:8]
    images = [i for i in project.images.all() if not i.is_before]
    related = (Project.objects.exclude(pk=project.pk).filter(Q(style=project.style) | Q(kind=project.kind))
               .prefetch_related("images")[:3])
    if len(related) < 3:
        related = Project.objects.exclude(pk=project.pk).prefetch_related("images")[:3]
    return render(request, "inspiration/project_detail.html", {
        "project": project, "images": images, "hero": project.hero, "before_after": project.before_after,
        "related": related, "saved_ids": saved_ids(request.user),
        "studio_url": f"/studio/new?style={project.style}&room_type={project.hero.room_type if project.hero else ''}",
    })
