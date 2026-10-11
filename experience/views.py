from django.shortcuts import render

from catalog.models import MaterialFinish

PRESETS = [("LIVING", "Living room"), ("DETAIL", "Sofa detail"), ("DINING", "Dining"), ("WINDOW", "Window wall"),
           ("ENTRY", "Entrance"), ("OVERVIEW", "Overview")]

OBJECTS = [("SOFA", "Sofa"), ("LOUNGE_CHAIR", "Lounge chair"), ("COFFEE_TABLE", "Coffee table"),
           ("TV_CONSOLE", "Media console"), ("DINING_TABLE", "Dining table"), ("DINING_CHAIRS", "Dining chairs"),
           ("FLOOR_LAMP", "Floor lamp"), ("WALL_PANELS", "Feature wall"), ("FLOOR", "Flooring"), ("WALLS", "Walls"),
           ("STAIRCASE", "Staircase")]


def explorer(request):
    """Interactive 3D explorer; finishes come from the MaterialFinish library so both pages agree."""
    finishes = {}
    for finish in MaterialFinish.objects.exclude(scene_key=""):
        finishes.setdefault(finish.get_scene_category_display(), []).append(finish)
    return render(request, "experience/explorer.html", {
        "presets": PRESETS, "objects": OBJECTS, "finish_groups": finishes,
    })


def render_still(request):
    """DEBUG-only page used by scripts/render_gallery.py to render original imagery."""
    from django.conf import settings
    from django.http import Http404

    if not settings.DEBUG:
        raise Http404
    return render(request, "experience/render.html")
