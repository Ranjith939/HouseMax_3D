import json
import logging

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.views.decorators.http import require_GET, require_POST
from django_ratelimit.decorators import ratelimit

from catalog.models import Category, Product
from consultations.forms import ConsultationForm
from search.services import recommend_for, search_products
from search.views import product_json

from . import content
from .story import STORY_LABELS, STORY_SCENES

log = logging.getLogger(__name__)

PRODUCT_WORDS = ("recommend", "suggest", "product", "furniture", "buy", "shop")
MAX_HISTORY = 10


def home(request):
    return render(request, "marketing/pages/home.html", {
        "features": content.FEATURES,
        "services": content.SERVICES,
        "recommended": recommend_for(request.user, limit=8),
        "consultation_form": ConsultationForm(),
        "story_scenes": STORY_SCENES,
        "story_labels": STORY_LABELS,
    })


@require_GET
def sitemap(request):
    from inspiration.models import Project

    urls = ["/", "/gallery", "/projects", "/studio", "/explore-3d", "/materials", "/shop", "/planner", "/about",
            "/contact", "/search"]
    urls += [p.get_absolute_url() for p in Project.objects.all()]
    urls += [f"/shop?category={c.pk}" for c in Category.objects.all()]
    urls += [f"/shop/{pk}" for pk in Product.objects.active().values_list("pk", flat=True)]
    xml = render_to_string("marketing/sitemap.xml", {"urls": urls, "SITE_URL": settings.SITE_URL})
    return HttpResponse(xml, content_type="application/xml")


def _matching_products(message, limit=3):
    words = [w for w in message.lower().split() if len(w) > 3 and w not in PRODUCT_WORDS]
    products = Product.objects.active().select_related("category")
    matches = list(search_products(products, " or ".join(words))[:limit]) if words else []
    return matches or list(products.filter(trending=True)[:limit])


def _ask_openai(message, history):
    from openai import OpenAI

    client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=30)
    messages = [{"role": "system", "content": content.AI_SYSTEM_PROMPT}]
    for turn in history[-MAX_HISTORY:]:
        if isinstance(turn, dict) and turn.get("role") in ("user", "assistant"):
            messages.append({"role": turn["role"], "content": str(turn.get("content", ""))[:2000]})
    messages.append({"role": "user", "content": message})
    completion = client.chat.completions.create(
        model=settings.OPENAI_MODEL, messages=messages, max_tokens=1000, temperature=0.7
    )
    return completion.choices[0].message.content


@login_required
@require_POST
@ratelimit(key="user", rate="20/m", block=True)
def ai_chat(request):
    """AI design assistant: product suggestions from the catalogue, otherwise an OpenAI reply."""
    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    message = str(payload.get("message", "")).strip()[:2000]
    history = payload.get("conversationHistory") or []
    if not message:
        return JsonResponse({"error": "Message is required"}, status=400)

    lowered = message.lower()
    if any(word in lowered for word in PRODUCT_WORDS):
        return JsonResponse({
            "response": "Based on your request, here are some products that might interest you:",
            "products": [product_json(p) for p in _matching_products(message)],
        })
    if "planner" in lowered or "3d" in lowered.split():
        return JsonResponse({
            "response": "Our 3D planner is perfect for visualising your space. Taking you there now…",
            "redirect": "/planner",
        })
    if not settings.OPENAI_API_KEY:
        return JsonResponse({"response": content.AI_FALLBACK})
    try:
        return JsonResponse({"response": _ask_openai(message, history if isinstance(history, list) else [])})
    except Exception:  # noqa: BLE001 - any provider failure degrades to a friendly reply
        log.exception("AI chat request failed")
        return JsonResponse({"error": "AI service temporarily unavailable. Please try again later."}, status=503)


def about(request):
    return render(request, "marketing/pages/about.html", {"principles": content.PRINCIPLES, "process": content.PROCESS})
