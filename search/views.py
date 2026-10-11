from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_POST

from accounts.utils import hx_trigger, is_htmx, login_required_htmx
from catalog.models import Category, Product

from .models import UserFavorite
from .services import recommend_for, record_search, search_products


@require_GET
def search_view(request):
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    products = Product.objects.active().select_related("category")
    if category:
        products = products.filter(category__name=category)
    results = list(search_products(products, q)[:24]) if q else []
    if q:
        record_search(request.user, q, category)
    history = request.user.searches.all()[:8] if request.user.is_authenticated else []
    context = {"q": q, "results": results, "category": category, "history": history}
    if is_htmx(request):
        return render(request, "search/_results.html", context)
    context["categories"] = Category.objects.all()
    context["recommended"] = recommend_for(request.user)
    return render(request, "search/index.html", context)


@login_required_htmx
@require_POST
def toggle_favorite(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    favorite, created = UserFavorite.objects.get_or_create(user=request.user, product=product)
    if not created:
        favorite.delete()
    response = render(request, "catalog/_favorite_button.html", {"product": product, "is_favorite": created})
    return hx_trigger(response, toast="Added to favorites" if created else "Removed from favorites")


@login_required_htmx
@require_POST
def clear_history(request):
    request.user.searches.all().delete()
    return render(request, "search/_history.html", {"history": []})


@require_GET
def recommendations_api(request):
    try:
        limit = max(1, min(int(request.GET.get("limit", 8)), 24))
    except ValueError:
        limit = 8
    products = recommend_for(request.user, limit=limit)
    return JsonResponse({"results": [product_json(p) for p in products]})


def product_json(product):
    return {
        "id": str(product.pk),
        "name": product.name,
        "price": str(product.price),
        "category": product.category.name if product.category else "",
        "image": product.image,
        "rating": str(product.rating),
        "trending": product.trending,
        "url": f"/shop/{product.pk}",
    }
