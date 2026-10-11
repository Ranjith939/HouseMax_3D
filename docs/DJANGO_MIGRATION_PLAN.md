# HouseMax → Django Migration Plan

> **Goal:** Rewrite HouseMax from a **Vite + React 18 + TypeScript + Supabase** SPA into a **Django 5.2 + HTMX + Tailwind CSS + PostgreSQL** server-rendered monolith, following the exact architecture patterns from `dotproject-django`.

---

## 1. Architecture Comparison

### Current HouseMax Stack (React SPA)
| Layer | Technology | Key Files |
|---|---|---|
| Frontend | Vite + React 18 + TypeScript | `App.tsx`, 11 pages in `src/pages/` |
| UI Library | shadcn/ui (Radix) + Tailwind CSS | `src/components/ui/` (40+ components) |
| State | 4 React Contexts | `AuthContext`, `CartContext`, `ThemeContext`, `RecommendationContext` |
| Data Layer | Supabase (Postgres + Auth + RLS) | 11 tables, 3 enums, 24 RLS policies |
| Edge Functions | Supabase Edge Functions | `supabase/functions/ai-chat/` |
| Routing | react-router-dom v6 (client-side) | 9 routes in `App.tsx` |
| Payments | Stripe (client-side) | `@stripe/react-stripe-js` |
| 3D Planner | Three.js / @react-three/fiber | 6 components in `components/planner/` |
| Analytics | react-ga4 | GA4 ID `G-1B7J4M18BF` |

### Target Django Stack (Server-Rendered)
| Layer | Technology | Pattern Source |
|---|---|---|
| Backend | Django 5.2 + Gunicorn | dotproject `config/settings.py` |
| Database | PostgreSQL via psycopg | dotproject `DATABASES` config |
| Templating | Django Templates + HTMX | dotproject `base.html` + `hx-*` |
| Styling | Tailwind CSS v4 (standalone binary) | dotproject `django-tailwind-cli` |
| Auth | Django session auth (email-based) | dotproject `accounts/` app |
| Forms | Django Forms + ModelForms | dotproject `accounts/forms.py` |
| Static Files | WhiteNoise | dotproject middleware stack |
| Rate Limiting | django-ratelimit | dotproject `@ratelimit` decorators |
| Config | django-environ (.env) | dotproject `env()` pattern |
| Admin | Django admin + custom staff views | dotproject `staff/views.py` |
| Payments | Stripe Python SDK (server-side) | Similar to dotproject Razorpay pattern |

---

## 2. Django App Decomposition

Map HouseMax's 11 Supabase tables + 4 React contexts + 11 pages into 9 Django apps:

```mermaid
graph LR
    config["config/<br>settings.py<br>urls.py<br>wsgi.py"]

    subgraph "User Domain"
        accounts["accounts/<br>User, Address,<br>Preferences"]
    end

    subgraph "Product Domain"
        catalog["catalog/<br>Category,<br>Subcategory,<br>Product"]
        search["search/<br>SearchHistory,<br>UserFavorite"]
    end

    subgraph "Commerce Domain"
        cart["cart/<br>CartItem"]
        orders["orders/<br>Order, OrderItem"]
    end

    subgraph "Feature Domain"
        planner["planner/<br>3D room planner<br>(JS bundle)"]
        consultations["consultations/<br>DesignConsultation"]
    end

    subgraph "Public Domain"
        marketing["marketing/<br>Home, static pages"]
        staff["staff/<br>Admin dashboard"]
    end

    config --> accounts
    config --> catalog
    config --> search
    config --> cart
    config --> orders
    config --> planner
    config --> consultations
    config --> marketing
    config --> staff
```

### Detailed Mapping

| Django App | React Source Files | Supabase Tables | RLS Policies Count |
|---|---|---|---|
| **accounts** | `AuthContext.tsx`, `Auth.tsx`, `Profile.tsx` | `user_profiles`, `user_addresses`, `user_preferences` | 8 policies → Django auth + view filtering |
| **catalog** | `Shop.tsx`, `RecommendedProducts.tsx` | `categories`, `subcategories`, `products` | 4 policies → public read + admin CRUD |
| **cart** | `CartContext.tsx`, `CartSidebar.tsx` | `cart_items` | 4 policies → `@login_required` + user filtering |
| **orders** | `Orders.tsx`, `Payment.tsx` | `orders`, `order_items` | 5 policies → `@login_required` + user filtering |
| **planner** | `Planner.tsx`, `PlanViewer.tsx`, `components/planner/*` (6 files) | — | — |
| **consultations** | Part of `Home.tsx` | `design_consultations` | 4 policies → user + admin filtering |
| **search** | `MLSearch.tsx`, `RecommendationContext.tsx` | `search_history`, `user_favorites` | 4 policies → user filtering |
| **marketing** | `Home.tsx` (29.5KB), `Navbar.tsx`, `Footer.tsx` | — | — |
| **staff** | `Admin.tsx` (42KB) | — | — |

---

## 3. Target Directory Structure

```
d:\HouseMax\
├── manage.py
├── requirements.txt
├── .env / .env.example
├── .python-version
├── ruff.toml
├── Dockerfile
├── docker-compose.yml
│
├── config/
│   ├── __init__.py
│   ├── settings.py              # django-environ, DATABASE_URL, Tailwind CLI, WhiteNoise
│   ├── urls.py                  # All routes in one place (dotproject pattern)
│   ├── csp.py                   # Content Security Policy middleware
│   ├── wsgi.py
│   └── asgi.py
│
├── accounts/
│   ├── __init__.py
│   ├── models.py                # User (AbstractUser), Address, Preferences
│   ├── views.py                 # login, register, logout, profile, password reset
│   ├── forms.py                 # LoginForm, RegisterForm, ProfileForm
│   ├── admin.py                 # UserAdmin with custom fieldsets
│   ├── utils.py                 # client_ip, safe_next helpers
│   ├── templatetags/
│   │   └── housemax.py          # Custom template tags
│   └── migrations/
│
├── catalog/
│   ├── __init__.py
│   ├── models.py                # Category, Subcategory, Product
│   ├── views.py                 # shop listing, product detail, HTMX search
│   ├── admin.py                 # Product admin with filters
│   ├── management/commands/
│   │   └── seed_products.py     # Load seed data
│   └── migrations/
│
├── cart/
│   ├── __init__.py
│   ├── models.py                # CartItem (unique user+product)
│   ├── views.py                 # add/remove/update (HTMX partial responses)
│   └── migrations/
│
├── orders/
│   ├── __init__.py
│   ├── models.py                # Order, OrderItem
│   ├── views.py                 # checkout, payment, webhook, order history
│   ├── admin.py
│   └── migrations/
│
├── planner/
│   ├── __init__.py
│   └── views.py                 # Serve planner page (JS bundle does the work)
│
├── consultations/
│   ├── __init__.py
│   ├── models.py                # DesignConsultation
│   ├── views.py                 # Submit form, status check
│   ├── forms.py                 # ConsultationForm
│   ├── admin.py                 # Status management
│   └── migrations/
│
├── search/
│   ├── __init__.py
│   ├── models.py                # SearchHistory, UserFavorite
│   ├── views.py                 # Full-text search, toggle favorites, recommendations
│   └── migrations/
│
├── marketing/
│   ├── __init__.py
│   ├── views.py                 # Home page, sitemap
│   ├── content.py               # Static data: features, testimonials, FAQ
│   ├── context_processors.py    # site_url, nav context
│   ├── forms.py                 # Contact form
│   └── templates/marketing/
│       ├── pages/
│       │   └── home.html
│       ├── partials/
│       └── icons/
│
├── staff/
│   ├── __init__.py
│   ├── views.py                 # Dashboard, product CRUD, order mgmt, user mgmt
│   └── templates/staff/
│
├── templates/
│   ├── base.html                # Master: nav, footer, HTMX, theme, CSP nonce
│   ├── 404.html
│   ├── 429.html
│   ├── accounts/
│   │   ├── login.html
│   │   ├── profile.html
│   │   └── password_reset.html
│   ├── catalog/
│   │   ├── shop.html
│   │   └── _product_card.html
│   ├── cart/
│   │   └── _cart_sidebar.html
│   ├── orders/
│   │   ├── list.html
│   │   ├── payment.html
│   │   └── payment_success.html
│   ├── planner/
│   │   ├── index.html
│   │   └── viewer.html
│   ├── consultations/
│   │   └── form.html
│   ├── search/
│   │   └── _results.html
│   └── partials/
│       ├── _navbar.html
│       ├── _footer.html
│       └── _ai_chat.html
│
├── static/
│   ├── css/
│   │   ├── globals.css
│   │   └── app.css
│   ├── js/
│   │   ├── htmx.min.js
│   │   ├── app.js               # Theme toggle, Alpine.js init
│   │   ├── planner.bundle.js    # Standalone Three.js bundle
│   │   └── ai-assistant.js      # Chat widget
│   ├── img/
│   └── vendor/
│
├── assets/
│   └── source.css               # Tailwind source (outside STATICFILES_DIRS)
│
└── root/
    ├── favicon.ico
    └── robots.txt
```

---

## 4. Phased Implementation Plan

### Phase 1: Foundation Setup (Week 1)

> [!IMPORTANT]
> Create the Django skeleton on a new branch. The React app continues serving production until this is ready.

| # | Task | Implementation Detail |
|---|---|---|
| 1.1 | **Create Django project** | `django-admin startproject config .` in `d:\HouseMax` on a `django-migration` branch |
| 1.2 | **Write requirements.txt** | Match dotproject: `Django~=5.2`, `psycopg[binary]~=3.3`, `django-environ~=0.14`, `gunicorn~=26.2`, `whitenoise~=6.12`, `django-tailwind-cli~=4.4`, `django-ratelimit~=4.1`, `stripe~=11.0`, `Pillow~=12.3` |
| 1.3 | **Configure settings.py** | Follow dotproject exactly: `env = environ.Env()`, `DATABASES = {"default": env.db("DATABASE_URL")}`, `AUTH_USER_MODEL = "accounts.User"`, `TAILWIND_CLI_VERSION = "4.2.4"`, WhiteNoise middleware, CSRF, session cookies |
| 1.4 | **Create all 9 apps** | `python manage.py startapp accounts catalog cart orders planner consultations search marketing staff` |
| 1.5 | **Register in INSTALLED_APPS** | Same pattern as dotproject: Django contrib apps → third-party → project apps |
| 1.6 | **Middleware stack** | Copy dotproject order: Security → CSP → WhiteNoise → Session → Common → CSRF → Auth → Messages → X-Frame → RateLimit |
| 1.7 | **CSP middleware** | Copy `config/csp.py` from dotproject, adjust for HouseMax domains |
| 1.8 | **Base template** | Create `templates/base.html` following dotproject pattern with HTMX, CSP nonce, theme script |
| 1.9 | **Tailwind setup** | `assets/source.css`, port color palette from `tailwind.config.ts` |
| 1.10 | **Static files** | Move images from `src/assets` → `static/img/`, icons → `static/icons/` |
| 1.11 | **Docker** | `docker-compose.yml` with `postgres:16` + Django dev server |
| 1.12 | **.env.example** | `SECRET_KEY`, `DATABASE_URL`, `DEBUG`, `ALLOWED_HOSTS`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` |

### Phase 2: Data Models (Week 2)

> Convert all 11 Supabase tables + 3 enums + RLS policies into Django ORM models.

**accounts/models.py** (following dotproject `User` pattern exactly):

```python
from django.contrib.auth.models import AbstractUser, UserManager as BaseUserManager
from django.contrib.postgres.fields import ArrayField
from django.db import models


class UserManager(BaseUserManager):
    """Email is the login; there is no username."""
    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.CUSTOMER)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields["role"] = User.Role.ADMIN
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer"
        ADMIN = "admin"
        DESIGNER = "designer"

    username = None
    first_name = models.CharField(max_length=80, blank=True)
    last_name = models.CharField(max_length=80, blank=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    bio = models.TextField(max_length=1000, blank=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.CUSTOMER, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name"]
    objects = UserManager()

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        self.is_staff = self.is_superuser = self.role == self.Role.ADMIN
        super().save(*args, **kwargs)


class Address(models.Model):
    class Type(models.TextChoices):
        HOME = "home"
        WORK = "work"
        OTHER = "other"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    type = models.CharField(max_length=10, choices=Type.choices, default=Type.HOME)
    name = models.CharField(max_length=120)
    address = models.TextField()
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80)
    zip_code = models.CharField(max_length=20)
    country = models.CharField(max_length=60)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["user", "is_default"])]


class Preferences(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="preferences")
    favorite_style = models.CharField(max_length=80, blank=True)
    budget_range = models.CharField(max_length=80, blank=True)
    room_types = ArrayField(models.CharField(max_length=50), default=list, blank=True, size=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

**All other models** (summary):

| App | Model | Key Fields | Django Feature |
|---|---|---|---|
| **catalog** | `Category` | name (unique), description, image_url | — |
| **catalog** | `Subcategory` | FK→Category, name; `unique_together=(category, name)` | — |
| **catalog** | `Product` | FK→Category/Subcategory, price (DecimalField 10,2), tags (ArrayField), popularity, rating, trending, stock_quantity, is_active | `GIN` index on name+description for search |
| **cart** | `CartItem` | FK→User, FK→Product, quantity; `unique_together=(user, product)` | — |
| **orders** | `Order` | FK→User, order_number (unique), status (TextChoices: 5 states), payment_status (4 states), amounts (DecimalField), addresses (JSONField) | `indexes=[("user","status")]` |
| **orders** | `OrderItem` | FK→Order, FK→Product (nullable, for snapshot), product_name, product_price, quantity, total_price | — |
| **consultations** | `DesignConsultation` | FK→User (nullable), name, email, phone, room_type, style, budget, timeline, message, status | `db_index=True` on status |
| **search** | `SearchHistory` | FK→User, query, category, clicked_products (ArrayField of UUIDs) | Index on created_at |
| **search** | `UserFavorite` | FK→User, FK→Product; `unique_together=(user, product)` | — |

| # | Task |
|---|---|
| 2.1 | Write all model files |
| 2.2 | Register `AUTH_USER_MODEL = "accounts.User"` |
| 2.3 | `python manage.py makemigrations` → `migrate` |
| 2.4 | Create `catalog/management/commands/seed_products.py` (load `002_seed_data.sql` products) |
| 2.5 | Create Django cache table: `python manage.py createcachetable` |

### Phase 3: Authentication (Week 3)

> Replace Supabase Auth (OTP, signInWithPassword) with Django session auth.

Following dotproject's exact patterns from `accounts/views.py` and `accounts/forms.py`:

| # | Task | Dotproject Pattern |
|---|---|---|
| 3.1 | **LoginForm** | `forms.Form` with email + password; `clean()` calls `authenticate()` (dotproject `LoginForm`) |
| 3.2 | **RegisterForm** | `forms.ModelForm` on User; `clean_email()` checks uniqueness; `save()` calls `set_password()` (dotproject `RegisterForm`) |
| 3.3 | **login_view** | `@ratelimit(key="ip", rate="20/15m")`, POST→`login(request, form.user)`→redirect (dotproject pattern) |
| 3.4 | **register_view** | Same ratelimit, POST→`form.save()`→`login()`→redirect |
| 3.5 | **logout_view** | `@require_POST`, `logout(request)`→redirect `/` |
| 3.6 | **logout_all_view** | Scan `Session.objects` for user_id, delete all (dotproject exact code) |
| 3.7 | **forgot_password** | Django's `PasswordResetForm.save()` with custom email template |
| 3.8 | **reset_password** | `urlsafe_base64_decode` + `default_token_generator.check_token` (dotproject pattern) |
| 3.9 | **profile** | `@login_required`, `ProfileForm(instance=User.objects.get(pk=request.user.pk))` — bind to copy, not request.user |
| 3.10 | **Templates** | `accounts/login.html` (combined login/register with toggle), `profile.html`, `password_reset.html` |
| 3.11 | **safe_next helper** | Validate `?next=` param to prevent open redirects (dotproject `utils.py`) |

### Phase 4: Catalog & Shop (Week 4)

> Port `Shop.tsx` (22KB) — category/subcategory filters, price sorting, product grid.

| # | Task | Details |
|---|---|---|
| 4.1 | **shop view** | Query params: `?category=`, `?subcategory=`, `?sort=price_asc`, `?search=`. Server-side filtering + pagination (dotproject `paginate()` helper) |
| 4.2 | **Full-text search** | `Product.objects.annotate(search=SearchVector("name","description")).filter(search=SearchQuery(q))` |
| 4.3 | **Product card partial** | `_product_card.html` — reusable include with HTMX add-to-cart button |
| 4.4 | **HTMX search** | `<input hx-get="/shop" hx-target="#product-grid" hx-trigger="keyup changed delay:300ms">` |
| 4.5 | **Admin registration** | `@admin.register(Category, Subcategory)` basic + `@admin.register(Product)` with `list_filter`, `search_fields` |
| 4.6 | **Seed command** | Convert `002_seed_data.sql` INSERT statements → Django `Product.objects.create()` |

### Phase 5: Cart & Checkout (Week 5)

> Port `CartContext.tsx` (localStorage-based) → database-backed `CartItem` + Stripe payment.

| # | Task | Details |
|---|---|---|
| 5.1 | **Cart model** | `CartItem(user, product, quantity)` with `unique_together` |
| 5.2 | **HTMX cart views** | `add_to_cart`: `@login_required @require_POST`, upsert CartItem, return `_cart_sidebar.html` partial. `remove_from_cart`, `update_quantity` same pattern |
| 5.3 | **Cart sidebar** | `_cart_sidebar.html` with `hx-swap="innerHTML"` on the sidebar div. Item count badge in navbar via HTMX OOB swap |
| 5.4 | **Checkout view** | Select shipping address → order summary → Stripe PaymentIntent |
| 5.5 | **Stripe integration** | Server-side: `stripe.PaymentIntent.create(amount, currency, metadata)`. Follow dotproject Razorpay pattern: `create_order()`, `verify_payment()`, `complete_payment()` — all with `transaction.atomic()` and `select_for_update()` |
| 5.6 | **Stripe webhook** | `@csrf_exempt @require_POST`, verify `stripe.Webhook.construct_event()` signature, on `payment_intent.succeeded` → create `Order + OrderItems`, clear cart |
| 5.7 | **Order history** | Port `Orders.tsx` → `orders/list.html`, paginated with status filter (dotproject submission pagination pattern) |

### Phase 6: Home & Marketing (Week 6)

> Port `Home.tsx` (29.5KB) — hero, features, testimonials, AI assistant.

| # | Task | Details |
|---|---|---|
| 6.1 | **content.py** | Extract all static data from `Home.tsx` into `marketing/content.py` (FAQ, features, testimonials, room types) — dotproject pattern |
| 6.2 | **Home view** | `TemplateView` with `extra_context` pointing to content data (dotproject `page()` helper) |
| 6.3 | **Navbar partial** | `_navbar.html`: responsive, cart badge (HTMX OOB), auth links, theme toggle. Include via `{% include %}` in base |
| 6.4 | **Footer partial** | `_footer.html` |
| 6.5 | **context_processors.py** | `site(request)` → inject `SITE_URL`, nav categories for all templates (dotproject pattern) |
| 6.6 | **Animations** | Replace Framer Motion → CSS `@keyframes` + `IntersectionObserver` in `static/js/app.js` |
| 6.7 | **AI Assistant** | Port `AIAssistant.tsx` → `static/js/ai-assistant.js` (vanilla JS chat widget) + Django view `/api/ai-chat` calling OpenAI/Gemini API server-side |
| 6.8 | **Consultation form** | Port from Home → `consultations/views.py` with `ConsultationForm(ModelForm)`, follow dotproject `_lead_form()` pattern with honeypot |

### Phase 7: Planner (Week 7)

> The 3D planner (Three.js/Blueprint3D) stays client-side JS.

| # | Task | Details |
|---|---|---|
| 7.1 | **Isolate planner code** | Extract `components/planner/` (6 files) + `constants/planner-entities.ts` + `hooks/useBP3D.ts` into a standalone Vite build |
| 7.2 | **Build as JS bundle** | `vite build --lib` → `static/js/planner.bundle.js` |
| 7.3 | **Django planner view** | Thin template `planner/index.html` extends `base.html`, loads the bundle with `<script src="{% static 'js/planner.bundle.js' %}">` |
| 7.4 | **PlanViewer** | Save/load plans via Django API endpoint (JSON) |

### Phase 8: Admin Dashboard (Week 8)

> Port `Admin.tsx` (42KB) — the largest React page.

Following dotproject `staff/views.py` patterns exactly:

| # | Task | Dotproject Pattern |
|---|---|---|
| 8.1 | **Access decorators** | `staff_required` (role in [admin, designer]) and `admin_required` (role == admin) — dotproject exact pattern |
| 8.2 | **Overview dashboard** | `revenue = Order.objects.filter(payment_status="paid").aggregate(total=Sum("total_amount"), count=Count("id"))`, `top_products`, `recent_orders` — dotproject `overview()` |
| 8.3 | **Product CRUD** | `ProductForm(ModelForm)`, `create_product`, `update_product`, `delete_product` — return HTMX partials or redirect (dotproject `after_class_change()` pattern: `redirect if not is_htmx`) |
| 8.4 | **Order management** | List orders with status filter, update status via POST (dotproject `decide_application` pattern) |
| 8.5 | **User management** | List users, search by name/email (dotproject `students()` view with `Q` filter) |
| 8.6 | **Consultation management** | List consultations, update status |
| 8.7 | **Pagination** | Dotproject `paginate()` + `page_info()` helper, `_pager.html` partial |

### Phase 9: Search & Recommendations (Week 8-9)

> Port `MLSearch.tsx` (14.5KB) + `RecommendationContext.tsx` (6.7KB).

| # | Task | Details |
|---|---|---|
| 9.1 | **Full-text search view** | `GET /search?q=...` → `Product.objects.annotate(rank=SearchRank(SearchVector("name","description", config="english"), SearchQuery(q))).filter(rank__gte=0.1).order_by("-rank")` |
| 9.2 | **Search history** | On each search, save `SearchHistory(user, query, category)` |
| 9.3 | **Recommendations engine** | Port the scoring algorithm from `RecommendationContext.generateRecommendations()` to Python: category frequency × 2 + tag match × 1.5 + trending boost + popularity + rating decay |
| 9.4 | **HTMX search** | Live search: `<input hx-get="/search" hx-target="#results" hx-trigger="keyup changed delay:300ms">` → return `_results.html` partial |
| 9.5 | **Favorites** | Toggle: `@login_required @require_POST`, `UserFavorite.objects.get_or_create()` or `.delete()` → return updated heart icon via HTMX |

### Phase 10: Polish & Deploy (Week 9-10)

| # | Task | Details |
|---|---|---|
| 10.1 | **Theme toggle** | JS in `app.js`: set `data-theme` on `<html>`, save to `localStorage` + cookie. CSS variables for dark/light. (dotproject base.html script) |
| 10.2 | **Google Analytics** | Template tag or inline script with GA4 ID, page tracking via `data-theme` changes |
| 10.3 | **SEO** | `{% block title %}`, meta descriptions, OG tags, `sitemap.xml` view (dotproject pattern), `robots.txt` in `root/` |
| 10.4 | **Security** | CSP middleware, `X_FRAME_OPTIONS="DENY"`, `SECURE_CONTENT_TYPE_NOSNIFF=True`, HSTS, secure cookies in production (dotproject exact settings) |
| 10.5 | **Error pages** | `404.html`, `429.html` (rate limit — dotproject `rate_limited` view), `500.html` |
| 10.6 | **Health endpoint** | `GET /health` → DB connectivity check → JSON (dotproject `health()` view) |
| 10.7 | **Logging** | Rotated file + console handler (dotproject `LOGGING` config) |
| 10.8 | **Tests** | Unit tests for models + views using Django `TestCase`; `PASSWORD_HASHERS = ["MD5PasswordHasher"]` for speed (dotproject trick) |
| 10.9 | **CI/CD** | GitHub Actions: ruff lint, `python manage.py test`, deploy |
| 10.10 | **Docker production** | Multi-stage Dockerfile: `collectstatic`, Gunicorn |
| 10.11 | **Data migration** | Export Supabase data → `seed_products.py` management command |

---

## 5. URL Routing Plan

Following dotproject's pattern: **all routes in `config/urls.py`**, no per-app URL includes.

```python
# config/urls.py
"""All routes in one place. Paths match the React app so bookmarks keep working."""

from django.contrib import admin
from django.urls import path

from accounts import views as accounts
from cart import views as cart
from catalog import views as catalog
from consultations import views as consultations
from marketing import views as marketing
from orders import views as orders
from planner import views as planner
from search import views as search
from staff import views as staff

urlpatterns = [
    # 🌐 Public marketing
    path("", marketing.home, name="home"),
    path("health", accounts.health),
    path("sitemap.xml", marketing.sitemap),

    # 🔐 Auth
    path("auth/login", accounts.login_view),
    path("auth/register", accounts.register_view),
    path("auth/logout", accounts.logout_view),
    path("auth/forgot-password", accounts.forgot_password),
    path("auth/reset-password/<uidb64>/<token>/", accounts.reset_password),
    path("profile", accounts.profile, name="profile"),

    # 🛍️ Catalog
    path("shop", catalog.shop, name="shop"),
    path("shop/<uuid:product_id>", catalog.product_detail),
    path("search", search.search_view),

    # 🛒 Cart (HTMX)
    path("cart/add", cart.add_to_cart),
    path("cart/remove/<uuid:item_id>", cart.remove_from_cart),
    path("cart/update/<uuid:item_id>", cart.update_quantity),

    # 💳 Orders & Payment
    path("payment", orders.payment, name="payment"),
    path("payment/create-intent", orders.create_payment_intent),
    path("payment/webhook", orders.stripe_webhook),
    path("payment/success/<int:order_id>", orders.payment_success, name="payment_success"),
    path("orders", orders.order_list, name="orders"),

    # 🏠 Planner
    path("planner", planner.index),
    path("planner/view", planner.viewer),
    path("planner/save", planner.save_plan),

    # 💬 Consultations
    path("consultation", consultations.submit),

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
    path("admin/orders", staff.orders),
    path("admin/orders/<uuid:order_id>/status", staff.update_order_status),
    path("admin/users", staff.users),
    path("admin/consultations", staff.consultation_list),
    path("admin/consultations/<uuid:consultation_id>/status", staff.update_consultation_status),

    # Django admin
    path("django-admin/", admin.site.urls),
]
```

---

## 6. Key Pattern Translations

### React Context → Django Equivalent

| React Context | State Location | Django Equivalent | Implementation |
|---|---|---|---|
| `AuthContext` | Supabase session | `request.user` (session middleware) | Django's `@login_required`, `request.user.is_authenticated` |
| `CartContext` | localStorage | `CartItem` DB model | HTMX partials, `request.user` filtered querysets |
| `ThemeContext` | React state + localStorage | Cookie + CSS `data-theme` | JS in base template + cookie middleware |
| `RecommendationContext` | React state + localStorage | Server-side Python function | `search/views.py:recommendations_api()` |

### Supabase RLS → Django Access Control

| RLS Pattern | Django Equivalent |
|---|---|
| `auth.uid() = user_id` (SELECT/UPDATE/DELETE) | `@login_required` + `queryset.filter(user=request.user)` |
| `auth.uid() = id` (profile) | `request.user.pk` check |
| `is_active = true` (public read) | `Product.objects.filter(is_active=True)` |
| Admin-only policies | `@admin_required` decorator checking `request.user.role == "admin"` |

### Supabase Edge Function → Django View

| Edge Function | Django Replacement |
|---|---|
| `ai-chat` | `marketing/views.py:ai_chat()` — `@login_required @require_POST`, call OpenAI/Gemini Python SDK, return `JsonResponse` |

---

## 7. Base Template Structure

Following dotproject's `base.html`:

```html
{% load static %}<!doctype html>
<html lang="en" data-theme="light">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/x-icon" href="{% static 'img/favicon.ico' %}" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="htmx-config" content='{"responseHandling":[...]}' />
    <meta name="description" content="{% block description %}HouseMax - Premium Interior Design{% endblock %}" />
    <title>{% block title %}HouseMax | Premium Interior Design{% endblock %}</title>
    <script nonce="{{ request.csp_nonce }}">
      try { var t = localStorage.getItem('theme'); if (t) document.documentElement.setAttribute('data-theme', t); } catch(e){}
    </script>
    <link rel="stylesheet" href="{% static 'css/globals.css' %}" />
    <link rel="stylesheet" href="{% static 'css/app.css' %}" />
    {% block page_css %}{% endblock %}
    <script src="{% static 'js/htmx.min.js' %}" defer></script>
    <script src="{% static 'js/app.js' %}" defer></script>
    {% block head_js %}{% endblock %}
  </head>
  <body hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>
    {% include "partials/_navbar.html" %}
    <main>
      {% block content %}{% endblock %}
    </main>
    {% include "partials/_footer.html" %}
    {% include "partials/_ai_chat.html" %}
  </body>
</html>
```

---

## 8. Risk Assessment

| Risk | Impact | Probability | Mitigation |
|---|---|---|---|
| **3D Planner** depends on React ecosystem (@react-three/fiber) | 🔴 High | Medium | Keep as standalone Vite build, embed via `<script>`. Falls back gracefully |
| **Supabase Auth → Django Auth** user data migration | 🟡 Medium | High | Export user_profiles → CSV → management command. Force password reset (Supabase uses bcrypt, Django uses PBKDF2) |
| **40+ shadcn/ui components** need rebuilding | 🟡 Medium | High | Replace with Tailwind + HTMX. Prioritize: buttons, inputs, modals, dropdowns, toast. Use Alpine.js for complex interactions |
| **AI Assistant** edge function rewrite | 🟡 Medium | Low | Straightforward: Python `openai` SDK call in a Django view |
| **Framer Motion** animations (used in Home, Shop) | 🟢 Low | High | CSS transitions + IntersectionObserver cover 90% of use cases |
| **Stripe client-side → server-side** | 🟢 Low | Low | Standard migration, well-documented by Stripe |
| **Cart localStorage → database** | 🟢 Low | Low | Simple CRUD operations, HTMX makes it seamless |

---

## 9. File-by-File Migration Checklist

### React Pages → Django Views + Templates

| Status | React File (Size) | Django View | Django Template |
|---|---|---|---|
| ☐ | `Home.tsx` (29.5 KB) | `marketing.home` | `marketing/pages/home.html` |
| ☐ | `Shop.tsx` (22 KB) | `catalog.shop` | `catalog/shop.html` |
| ☐ | `Auth.tsx` (11 KB) | `accounts.login_view` + `register_view` | `accounts/login.html` |
| ☐ | `Profile.tsx` (26.6 KB) | `accounts.profile` | `accounts/profile.html` |
| ☐ | `Admin.tsx` (42 KB) | `staff.overview` + 8 sub-views | `staff/overview.html` + partials |
| ☐ | `Orders.tsx` (20.5 KB) | `orders.order_list` | `orders/list.html` |
| ☐ | `Payment.tsx` (15.7 KB) | `orders.payment` | `orders/payment.html` |
| ☐ | `Planner.tsx` (610 B) | `planner.index` | `planner/index.html` (JS bundle) |
| ☐ | `PlanViewer.tsx` (769 B) | `planner.viewer` | `planner/viewer.html` (JS bundle) |

### React Components → Django Partials

| Status | React Component (Size) | Django Partial | Interactivity |
|---|---|---|---|
| ☐ | `Navbar.tsx` (4.7 KB) | `partials/_navbar.html` | HTMX cart badge OOB |
| ☐ | `Footer.tsx` (2.3 KB) | `partials/_footer.html` | Static |
| ☐ | `CartSidebar.tsx` (4.8 KB) | `cart/_cart_sidebar.html` | HTMX add/remove/update |
| ☐ | `MLSearch.tsx` (14.5 KB) | `search/_results.html` | HTMX live search |
| ☐ | `RecommendedProducts.tsx` (11.3 KB) | `catalog/_recommendations.html` | Server-side scoring |
| ☐ | `AIAssistant.tsx` (13.8 KB) | `partials/_ai_chat.html` + `ai-assistant.js` | Vanilla JS + fetch API |
| ☐ | `ThemeToggle.tsx` (1.8 KB) | Inline in `_navbar.html` | JS cookie toggle |
| ☐ | `LoadingSpinner.tsx` (962 B) | CSS spinner class | Pure CSS |
| ☐ | `AnimatedCard.tsx` (826 B) | CSS animation class | IntersectionObserver |
| ☐ | `ScrollReveal.tsx` (1.2 KB) | CSS + IntersectionObserver | JS in `app.js` |

### React Contexts → Django Replacements

| Status | React Context (Size) | Django Replacement |
|---|---|---|
| ☐ | `AuthContext.tsx` (3.7 KB) | Django session auth (`request.user`) |
| ☐ | `CartContext.tsx` (3.1 KB) | `CartItem` model + HTMX views |
| ☐ | `ThemeContext.tsx` (1.9 KB) | Cookie + CSS variable toggle |
| ☐ | `RecommendationContext.tsx` (6.7 KB) | `search/views.py` Python scoring function |

### Supabase → Django

| Status | Supabase Component | Django Replacement |
|---|---|---|
| ☐ | `supabase/migrations/001_initial_schema.sql` (14KB, 11 tables) | 9 Django app models + `makemigrations` |
| ☐ | `supabase/migrations/002_seed_data.sql` (14KB) | `seed_products.py` management command |
| ☐ | `supabase/functions/ai-chat/` | `marketing/views.py:ai_chat()` Django view |
| ☐ | Supabase Auth (OTP, email/password) | Django session auth (email/password + reset) |
| ☐ | 24 RLS policies | `@login_required` + queryset `.filter(user=request.user)` |
| ☐ | `src/supabase.js` (client init) | Not needed (server-side ORM) |
| ☐ | `src/integrations/supabase/types.ts` (16KB) | Django models ARE the types |

---

## 10. Dependencies Comparison

| React Package | Purpose | Django Replacement |
|---|---|---|
| `@supabase/supabase-js` | Database + Auth | `django` + `psycopg` |
| `@stripe/react-stripe-js` | Client payment | `stripe` (Python SDK) |
| `react-router-dom` | Client routing | Django URL conf |
| `@tanstack/react-query` | Data fetching | Django ORM querysets |
| `react-hook-form` + `zod` | Form validation | Django Forms |
| `framer-motion` | Animations | CSS transitions |
| `lucide-react` | Icons | SVG icon includes |
| `shadcn/ui` (40+ components) | UI library | Tailwind CSS + HTMX + Alpine.js |
| `@react-three/fiber` | 3D rendering | Keep as standalone JS bundle |
| `recharts` | Charts | Chart.js or server-rendered SVG |
| `react-ga4` | Analytics | Django template script tag |
| `sonner` | Toast notifications | HTMX response headers or Alpine.js toast |
| `tailwindcss` (Node) | CSS utility | `django-tailwind-cli` (no Node) |

---

> [!TIP]
> **Recommended execution order:** Phase 1-3 first (foundation + auth = working app). Then Phase 4+5 (catalog + cart = core commerce). Phase 6-7 can run in parallel. Phase 8-9 are lower priority. Phase 10 is continuous.

> [!NOTE]
> **The 3D Planner is the only part that stays as JavaScript.** Everything else becomes server-rendered Django templates with HTMX for interactivity. This dramatically simplifies the stack while preserving all functionality.
