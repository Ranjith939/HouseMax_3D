# HOUSEMAX

### AI-powered interior design, 3D visualisation and furniture shop

HOUSEMAX lets people explore interior concepts, restyle a photo of their own room with AI, walk through rooms in 3D,
plan a floor plan, try materials, and buy the furniture, all in one Django site. Prices are in INR.

**Stack:** Django 5.2 · PostgreSQL · HTMX · Tailwind CSS v4 · Three.js + GSAP (original procedural 3D scenes) ·
Stripe · OpenAI (assistant and studio, optional).

## What's in the app

| App | What it does |
|---|---|
| `accounts` | Email login/registration, password reset, profile, addresses, design preferences, sign out everywhere |
| `catalog` | Categories, products, shop with filters/sort/pagination, product pages, `seed_products` command |
| `cart` | Database cart with an HTMX slide-over drawer |
| `orders` | Checkout, Stripe PaymentIntents + webhook (or demo mode), order history, cancellation/refund |
| `search` | Postgres full-text search, search history, favourites, the recommendation engine |
| `consultations` | Free design consultation form (with honeypot) |
| `planner` | Blueprint3D planner/viewer pages and saved plans |
| `marketing` | Home page, sitemap, AI assistant API (OpenAI, server-side) |
| `staff` | `/admin` dashboard: stats, products, orders, users, consultations, enquiries (Django admin is at `/django-admin/`) |
| `inspiration` | Design gallery (`/gallery`) and concept projects (`/projects`) with original 3D renders |
| `studio` | AI Design Studio (`/studio`): room photo upload, brief, generation, before/after |
| `experience` | Interactive 3D Explorer (`/explore-3d`) |

Other pages: materials library (`/materials`), about (`/about`), contact (`/contact`), user dashboard
(`/dashboard`) and the homepage 3D scroll story. See [`docs/AUDIT.md`](docs/AUDIT.md) for the page inventory
and open items, and [`docs/3D_ASSETS.md`](docs/3D_ASSETS.md) for the 3D scenes.

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                   # then edit DATABASE_URL, SECRET_KEY, etc.
python manage.py migrate
python manage.py createcachetable
python manage.py seed_content          # catalogue (prices in INR), materials library and concept projects
python manage.py createsuperuser
python manage.py tailwind runserver    # builds the CSS and starts http://localhost:8000
```

Or run everything with Docker: `docker compose up`.

Notes:

- **Payments.** With no `STRIPE_SECRET_KEY`, checkout runs in demo mode and marks orders paid immediately
  . With keys set, the browser confirms a PaymentIntent via Stripe's Payment Element
  and `/payment/webhook` marks the order paid. Point a Stripe webhook at it and set `STRIPE_WEBHOOK_SECRET`.
- **AI assistant.** Set `OPENAI_API_KEY` to get real answers; without it the assistant still recommends
  products and links to the planner.
- **Static assets.** `public/` (3D planner, product photos, favicon, robots.txt) is served from the site root by
  WhiteNoise; everything else is in `static/`.
- **Tests.** `python manage.py test` (needs PostgreSQL), lint with `ruff check .`.

## Project layout

| Path | Contents |
|---|---|
| `config/` | Settings, URLs (all routes in `config/urls.py`), CSP middleware |
| `accounts/ catalog/ cart/ orders/ search/ consultations/ planner/ marketing/ staff/ inspiration/ studio/ experience/` | Django apps |
| `templates/`, `assets/source.css`, `static/` | Templates, Tailwind source, JS (including `static/js/three/`), images, vendored libraries |
| `public/` | Blueprint3D planner (`public/bp3d`), product photos, favicon, robots.txt |
| `scripts/` | Render the story stills and gallery imagery, export the GLB model |
| `docs/` | Audit and page inventory, 3D asset guide, original migration plan |
