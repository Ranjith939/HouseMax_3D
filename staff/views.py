from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from accounts.utils import is_htmx, page_info, paginate, redirect_back
from catalog.models import Category, Product
from consultations.models import DesignConsultation
from orders.models import Order, OrderItem
from search.models import SearchHistory

from .forms import ProductForm


def staff_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.role not in (User.Role.ADMIN, User.Role.DESIGNER):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.role != User.Role.ADMIN:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


@staff_required
def overview(request):
    paid = Order.objects.filter(payment_status=Order.PaymentStatus.PAID)
    revenue = paid.aggregate(total=Sum("total_amount"), count=Count("id"))
    month_start = timezone.now() - timedelta(days=30)
    monthly = paid.filter(created_at__gte=month_start).aggregate(total=Sum("total_amount"))["total"] or 0
    customers = User.objects.filter(role=User.Role.CUSTOMER).count()
    buyers = paid.values("user").distinct().count()
    top_products = (
        OrderItem.objects.filter(order__payment_status=Order.PaymentStatus.PAID)
        .values("product_name").annotate(units=Sum("quantity"), revenue=Sum("total_price"))
        .order_by("-revenue")[:5]
    )
    categories = (
        Category.objects.annotate(products_count=Count("products", filter=Q(products__is_active=True)))
        .order_by("-products_count")
    )
    top_searches = (
        SearchHistory.objects.values("query").annotate(n=Count("id")).order_by("-n")[:8]
    )
    return render(request, "staff/overview.html", {
        "stats": {
            "products": Product.objects.active().count(),
            "users": User.objects.count(),
            "orders": Order.objects.count(),
            "revenue": revenue["total"] or 0,
            "monthly_revenue": monthly,
            "avg_order": (revenue["total"] or 0) / revenue["count"] if revenue["count"] else 0,
            "conversion": round(100 * buyers / customers, 1) if customers else 0,
            "searches": SearchHistory.objects.count(),
            "pending_consultations": DesignConsultation.objects.filter(status="pending").count(),
            "low_stock": Product.objects.active().filter(stock_quantity__lt=5).count(),
        },
        "top_products": top_products,
        "categories": categories,
        "top_searches": top_searches,
        "recent_orders": Order.objects.select_related("user")[:8],
    })


@staff_required
def products(request):
    qs = Product.objects.select_related("category")
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category:
        qs = qs.filter(category_id=category) if category != "none" else qs.filter(category=None)
    page = paginate(request, qs.order_by("name"), per_page=20)
    context = {"q": q, "category": category, "categories": Category.objects.all(), **page_info(request, page)}
    template = "staff/_product_rows.html" if is_htmx(request) else "staff/products.html"
    return render(request, template, context)


def _product_form(request, product=None):
    form = ProductForm(request.POST or None, instance=product)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        messages.success(request, f"Saved {saved.name}.")
        return redirect("/admin/products")
    return render(request, "staff/product_form.html", {"form": form, "product": product})


@staff_required
def create_product(request):
    return _product_form(request)


@staff_required
def edit_product(request, product_id):
    return _product_form(request, get_object_or_404(Product, pk=product_id))


@admin_required
@require_POST
def delete_product(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    product.delete()
    messages.success(request, f"Deleted {product.name}.")
    if is_htmx(request):
        return render(request, "staff/_empty.html")
    return redirect("/admin/products")


@staff_required
@require_POST
def toggle_trending(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    product.trending = not product.trending
    product.save(update_fields=["trending", "updated_at"])
    if is_htmx(request):
        return render(request, "staff/_product_row.html", {"product": product})
    return redirect("/admin/products")


@staff_required
def orders(request):
    qs = Order.objects.select_related("user").prefetch_related("items")
    status = request.GET.get("status", "")
    q = request.GET.get("q", "").strip()
    if status in Order.Status.values:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(Q(order_number__icontains=q) | Q(user__email__icontains=q))
    page = paginate(request, qs, per_page=20)
    return render(request, "staff/orders.html", {
        "status": status, "q": q, "statuses": Order.Status.choices, **page_info(request, page),
    })


@staff_required
@require_POST
def update_order_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    status = request.POST.get("status")
    if status in Order.Status.values:
        order.status = status
        order.save(update_fields=["status", "updated_at"])
        messages.success(request, f"{order.order_number} marked {status}.")
    if is_htmx(request):
        return render(request, "staff/_order_row.html", {"order": order, "statuses": Order.Status.choices})
    return redirect_back(request, "/admin/orders")


@staff_required
def users(request):
    qs = User.objects.annotate(order_count=Count("orders")).order_by("-created_at")
    q = request.GET.get("q", "").strip()
    role = request.GET.get("role", "")
    if q:
        qs = qs.filter(Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    if role in User.Role.values:
        qs = qs.filter(role=role)
    page = paginate(request, qs, per_page=25)
    return render(request, "staff/users.html", {"q": q, "role": role, "roles": User.Role.choices,
                                                **page_info(request, page)})


@admin_required
@require_POST
def update_user_role(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    role = request.POST.get("role")
    if user.pk == request.user.pk:
        messages.error(request, "You can't change your own role.")
    elif role in User.Role.values:
        user.role = role
        user.save()
        messages.success(request, f"{user.email} is now {role}.")
    return redirect_back(request, "/admin/users")


@staff_required
def consultation_list(request):
    qs = DesignConsultation.objects.select_related("user")
    status = request.GET.get("status", "")
    if status in DesignConsultation.Status.values:
        qs = qs.filter(status=status)
    page = paginate(request, qs, per_page=20)
    return render(request, "staff/consultations.html", {
        "status": status, "statuses": DesignConsultation.Status.choices, **page_info(request, page),
    })


@staff_required
@require_POST
def update_consultation_status(request, consultation_id):
    consultation = get_object_or_404(DesignConsultation, pk=consultation_id)
    status = request.POST.get("status")
    if status in DesignConsultation.Status.values:
        consultation.status = status
        consultation.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Consultation from {consultation.name} marked {status}.")
    return redirect_back(request, "/admin/consultations")


@staff_required
def enquiries(request):
    from consultations.models import Enquiry

    qs = Enquiry.objects.select_related("user")
    status = request.GET.get("status", "")
    if status in Enquiry.Status.values:
        qs = qs.filter(status=status)
    page = paginate(request, qs, per_page=20)
    return render(request, "staff/enquiries.html", {"status": status, "statuses": Enquiry.Status.choices,
                                                    **page_info(request, page)})


@staff_required
@require_POST
def update_enquiry_status(request, enquiry_id):
    from consultations.models import Enquiry

    enquiry = get_object_or_404(Enquiry, pk=enquiry_id)
    if request.POST.get("status") in Enquiry.Status.values:
        enquiry.status = request.POST["status"]
        enquiry.save(update_fields=["status"])
        messages.success(request, f"Enquiry from {enquiry.name} marked {enquiry.get_status_display().lower()}.")
    return redirect_back(request, "/admin/enquiries")
