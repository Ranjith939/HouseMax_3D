"""All routes in one place. Paths match the original site so bookmarks keep working."""

from django.conf import settings
from django.contrib import admin
from django.urls import path
from django.views.generic import RedirectView

from accounts import views as accounts
from cart import views as cart
from catalog import views as catalog
from consultations import views as consultations
from experience import views as experience
from inspiration import views as inspiration
from marketing import views as marketing
from orders import views as orders
from planner import views as planner
from search import views as search
from staff import views as staff
from studio import views as studio

urlpatterns = [
    # 🌐 Public marketing
    path("", marketing.home, name="home"),
    path("health", accounts.health),
    path("sitemap.xml", marketing.sitemap),
    path("about", marketing.about, name="about"),

    # 🔐 Auth
    path("auth", RedirectView.as_view(url="/auth/login", query_string=True)),
    path("auth/login", accounts.login_view, name="login"),
    path("auth/register", accounts.register_view),
    path("auth/logout", accounts.logout_view),
    path("auth/logout-all", accounts.logout_all_view),
    path("auth/forgot-password", accounts.forgot_password),
    path("auth/reset-password/<uidb64>/<token>/", accounts.reset_password, name="password_reset_confirm"),
    path("profile", accounts.profile, name="profile"),
    path("dashboard", accounts.dashboard, name="dashboard"),
    path("profile/addresses/new", accounts.address_form),
    path("profile/addresses/<uuid:address_id>/edit", accounts.address_form),
    path("profile/addresses/<uuid:address_id>/delete", accounts.address_delete),

    # 🛍️ Catalog
    path("shop", catalog.shop, name="shop"),
    path("shop/<uuid:product_id>", catalog.product_detail),
    path("materials", catalog.materials, name="materials"),
    path("search", search.search_view),
    path("search/history/clear", search.clear_history),

    # 🛒 Cart (HTMX)
    path("cart", cart.view_cart),
    path("cart/add", cart.add_to_cart),
    path("cart/remove/<uuid:item_id>", cart.remove_from_cart),
    path("cart/update/<uuid:item_id>", cart.update_quantity),

    # 💳 Orders & Payment
    path("payment", orders.payment, name="payment"),
    path("payment/create-intent", orders.create_payment_intent),
    path("payment/webhook", orders.stripe_webhook),
    path("payment/success/<uuid:order_id>", orders.payment_success, name="payment_success"),
    path("orders", orders.order_list, name="orders"),
    path("orders/<uuid:order_id>", orders.order_detail),
    path("orders/<uuid:order_id>/cancel", orders.cancel_order),

    # 🏠 Planner
    path("planner", planner.index),
    path("planner/view", planner.viewer),
    path("planner/save", planner.save_plan),
    path("planner/plans/<uuid:plan_id>.json", planner.plan_json),
    path("planner/plans/<uuid:plan_id>/delete", planner.delete_plan),

    # 🖼️ Inspiration
    path("gallery", inspiration.gallery, name="gallery"),
    path("gallery/save/<int:image_id>", inspiration.toggle_saved),
    path("projects", inspiration.projects, name="projects"),
    path("projects/<slug:slug>", inspiration.project_detail, name="project_detail"),

    # 🤖 AI Design Studio
    path("studio", studio.landing, name="studio"),
    path("studio/new", studio.new),
    path("studio/<uuid:session_id>", studio.detail),
    path("studio/<uuid:session_id>/generate", studio.generate),
    path("studio/<uuid:session_id>/status", studio.status),
    path("studio/<uuid:session_id>/delete", studio.delete),
    path("studio/<uuid:session_id>/<str:kind>", studio.media),

    # 🧭 3D experience
    path("explore-3d", experience.explorer, name="explorer"),
    path("dev/render", experience.render_still),

    # 💬 Consultations
    path("consultation", consultations.submit),
    path("contact", consultations.contact, name="contact"),

    # ⭐ Favorites
    path("favorites/toggle/<uuid:product_id>", search.toggle_favorite),

    # 🤖 AI
    path("api/ai-chat", marketing.ai_chat),
    path("api/recommendations", search.recommendations_api),

    # 👨‍💼 Staff/Admin
    path("admin", staff.overview),
    path("admin/products", staff.products),
    path("admin/products/create", staff.create_product),
    path("admin/products/<uuid:product_id>/edit", staff.edit_product),
    path("admin/products/<uuid:product_id>/delete", staff.delete_product),
    path("admin/products/<uuid:product_id>/trending", staff.toggle_trending),
    path("admin/orders", staff.orders),
    path("admin/orders/<uuid:order_id>/status", staff.update_order_status),
    path("admin/users", staff.users),
    path("admin/users/<uuid:user_id>/role", staff.update_user_role),
    path("admin/consultations", staff.consultation_list),
    path("admin/consultations/<uuid:consultation_id>/status", staff.update_consultation_status),

    path("admin/enquiries", staff.enquiries),
    path("admin/enquiries/<uuid:enquiry_id>/status", staff.update_enquiry_status),

    # Django admin
    path("django-admin/", admin.site.urls),
]

if settings.DEBUG:
    from django.conf.urls.static import static

    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
