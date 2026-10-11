"""Product search and the recommendation engine ported from RecommendationContext.tsx."""

from datetime import timedelta

from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db.models import Q
from django.utils import timezone

from catalog.models import Product

from .models import SearchHistory

SEARCH_VECTOR = SearchVector("name", "description", config="english")


def search_products(queryset, q):
    """Full-text ranked search over name/description, with substring and tag fallbacks."""
    q = (q or "").strip()
    if not q:
        return queryset
    query = SearchQuery(q, config="english", search_type="websearch")
    words = [w for w in q.lower().split() if w]
    return (
        queryset.annotate(rank=SearchRank(SEARCH_VECTOR, query))
        .filter(Q(rank__gte=0.01) | Q(name__icontains=q) | Q(tags__overlap=words) | Q(category__name__icontains=q))
        .order_by("-rank", "-popularity")
        .distinct()
    )


def record_search(user, query, category=""):
    """Save a search; keystrokes of live search within two minutes collapse into one entry."""
    query = query.strip()[:200]
    if not (user.is_authenticated and query):
        return
    last = SearchHistory.objects.filter(user=user).first()
    recent = last and timezone.now() - last.created_at < timedelta(minutes=2)
    if recent and (query.lower().startswith(last.query.lower()) or last.query.lower().startswith(query.lower())):
        last.query, last.category = query, category[:120]
        last.save(update_fields=["query", "category"])
        return
    SearchHistory.objects.create(user=user, query=query, category=category[:120])


def recommend_for(user, limit=8, products=None):
    """Score active products against the user's last 20 searches.

    category frequency x 2 + tag match x 1.5 + clicked boost + trending/popularity/rating, with a
    30-day decay on each search, mirroring generateRecommendations() in the React app.
    """
    products = list(products if products is not None else Product.objects.active().select_related("category"))
    history = list(SearchHistory.objects.filter(user=user)[:20]) if user and user.is_authenticated else []
    if not history:
        trending = [p for p in products if p.trending or p.popularity > 0.8]
        return sorted(trending, key=lambda p: p.popularity, reverse=True)[:limit]

    now = timezone.now()
    category_freq, tag_freq, clicked = {}, {}, set()
    for search in history:
        days = (now - search.created_at) / timedelta(days=1)
        weight = max(0.1, 1 - days / 30)
        if search.category:
            category_freq[search.category] = category_freq.get(search.category, 0) + weight
        clicked.update(search.clicked_products)
        for word in search.query.lower().split():
            if len(word) > 2:
                tag_freq[word] = tag_freq.get(word, 0) + weight
    recently_clicked = {pid for s in history[:5] for pid in s.clicked_products}

    def score(product):
        total = 0.0
        if product.category and product.category.name in category_freq:
            total += category_freq[product.category.name] * 2
        for tag in product.tags:
            total += tag_freq.get(tag.lower(), 0) * 1.5
        if product.id in clicked:
            total += 3
        if product.trending:
            total += 1
        total += float(product.popularity) + (float(product.rating) - 3) * 0.5
        if product.id in recently_clicked:
            total *= 0.3
        return total

    return sorted(products, key=score, reverse=True)[:limit]


def record_click(user, product_id, query):
    """Attach a product click to the user's most recent matching search (feeds the recommender)."""
    if not (user.is_authenticated and query):
        return
    search = SearchHistory.objects.filter(user=user, query=query.strip()[:200]).first()
    if search and product_id not in search.clicked_products:
        search.clicked_products = [*search.clicked_products, product_id][-50:]
        search.save(update_fields=["clicked_products"])
