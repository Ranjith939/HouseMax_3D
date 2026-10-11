from django.shortcuts import get_object_or_404, render

from accounts.utils import is_htmx, page_info, paginate
from search.services import record_click, record_search, search_products

from .models import Category, Product

SORTS = {
    "popularity": ("-popularity", "name"),
    "rating": ("-rating", "-popularity"),
    "price_asc": ("price",),
    "price_desc": ("-price",),
}


def shop(request):
    categories = Category.objects.prefetch_related("subcategories")
    products = Product.objects.active().select_related("category", "subcategory")

    category = request.GET.get("category", "")
    subcategory = request.GET.get("subcategory", "")
    sort = request.GET.get("sort", "popularity")
    q = request.GET.get("search", "").strip()
    view = "list" if request.GET.get("view") == "list" else "grid"

    selected = next((c for c in categories if str(c.id) == category), None)
    if selected:
        products = products.filter(category=selected)
        if subcategory in {str(sub.id) for sub in selected.subcategories.all()}:
            products = products.filter(subcategory_id=subcategory)
        else:
            subcategory = ""
    else:
        subcategory = ""
    if q:
        products = search_products(products, q)
        if not request.GET.get("page"):
            record_search(request.user, q, selected.name if selected else "")
    if sort in SORTS and not (q and sort == "popularity"):
        products = products.order_by(*SORTS[sort])

    page = paginate(request, products, per_page=12)
    context = {
        "categories": categories,
        "selected_category": selected,
        "subcategory": subcategory,
        "sort": sort,
        "q": q,
        "view": view,
        **page_info(request, page),
    }
    if is_htmx(request) and request.headers.get("HX-Target") == "product-grid":
        return render(request, "catalog/_product_grid.html", {**context, "oob_filters": True})
    return render(request, "catalog/shop.html", context)


def product_detail(request, product_id):
    product = get_object_or_404(Product.objects.active().select_related("category", "subcategory"), pk=product_id)
    record_click(request.user, product.pk, request.GET.get("q", ""))
    related = Product.objects.active().filter(category=product.category).exclude(pk=product.pk)[:4]
    return render(request, "catalog/product_detail.html", {
        "product": product,
        "related": related,
    })


def materials(request):
    """Materials library + furniture collections.

    Finishes come from MaterialFinish; products are real catalogue data.
    """
    from inspiration.models import Project

    from .models import MaterialFinish

    category = request.GET.get("category", "")
    finishes = MaterialFinish.objects.prefetch_related("projects")
    if category in MaterialFinish.Category.values:
        finishes = finishes.filter(category=category)
    project = Project.objects.filter(slug=request.GET.get("project", "")).first()
    highlight = set(project.finishes.values_list("pk", flat=True)) if project else set()
    order = ["wood", "stone", "flooring", "wall", "fabric", "metal"]
    groups = {}
    for f in sorted(finishes, key=lambda f: (order.index(f.category), f.sort_order)):
        groups.setdefault(f.get_category_display(), []).append(f)
    collections = []
    for cat in Category.objects.all():
        items = list(Product.objects.active().filter(category=cat).order_by("-popularity")[:4])
        if items:
            collections.append((cat, items, cat.products.filter(is_active=True).count()))
    return render(request, "catalog/materials.html", {
        "groups": groups, "categories": MaterialFinish.Category.choices, "category": category,
        "project": project, "highlight": highlight, "collections": collections,
    })
