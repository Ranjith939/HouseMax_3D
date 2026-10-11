# HOUSEMAX 🏡  
### AI-Powered Interior Design & Furniture E-Commerce Platform

HOUSEMAX is an integrated interior design platform that allows users to **design rooms in 2D/3D**, receive **AI-powered design recommendations**, and **purchase furniture** from a built-in e-commerce store — all in one seamless experience.

🚧 **Project Status:** MVP / Demo  
💡 **Focus:** Interior design visualization + shopping experience  
🌍 **Localization:** INR pricing (India-focused)

---

## 📌 Overview

HOUSEMAX bridges the gap between **visual interior planning** and **online furniture shopping**.  
Instead of imagining how furniture might look, users can design their rooms interactively, experiment with layouts, textures, and decor, and directly buy matching products.

The platform is designed as a **frontend-first, serverless web application** with modern tooling and scalable architecture in mind.

---

## 🐍 Django version (server-rendered)

The app has been ported to **Django 5.2 + HTMX + Tailwind CSS v4 + PostgreSQL**, following
[`docs/DJANGO_MIGRATION_PLAN.md`](docs/DJANGO_MIGRATION_PLAN.md). It lives alongside the React app
(`src/`) so both can run while the switch-over happens.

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

### Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cat .env.example >> .env       # Django reads .env too; Vite only uses the VITE_* keys
createdb housemax              # or: docker compose up db
python manage.py migrate
python manage.py createcachetable
python manage.py seed_content          # catalogue (prices in INR), materials library and concept projects
python manage.py createsuperuser
python manage.py tailwind runserver    # builds CSS with the Tailwind standalone CLI and starts the server
```

Or run everything with Docker: `docker compose up`.

Notes:

- **Payments.** With no `STRIPE_SECRET_KEY`, checkout runs in demo mode and marks orders paid immediately
  (like the old React flow). With keys set, the browser confirms a PaymentIntent via Stripe's Payment Element
  and `/payment/webhook` marks the order paid. Point a Stripe webhook at it and set `STRIPE_WEBHOOK_SECRET`.
- **AI assistant.** Set `OPENAI_API_KEY` to get real answers; without it the assistant still recommends
  products and links to the planner.
- **Static assets.** Vite's `public/` folder (planner, product photos, plans, favicon, robots.txt) is served
  from the site root by WhiteNoise, so the planner and image URLs are unchanged.
- **Tests.** `python manage.py test` (needs PostgreSQL), lint with `ruff check .`.

---

## ✨ Key Features

- 🧱 Interactive **2D / 3D Room Planner**
- 🛋️ Drag-and-drop furniture, fixtures, and decor
- 🎨 Wall & floor texture customization
- 🤖 **AI Design Assistant** for personalized recommendations
- 🛒 Integrated **e-commerce shop** with cart & checkout flow
- 👤 User authentication & saved designs
- 🇮🇳 **INR pricing localization**
- 🌗 Light / Dark theme support

---

## 🛠️ Tech Stack

### Frontend
- **React** (Vite)
- **TypeScript**
- **Tailwind CSS** + shadcn-ui
- **Three.js** / `@react-three/fiber` (3D rendering)

### Backend & Services
- **Supabase**
  - Authentication
  - PostgreSQL (planned full migration)
- **LocalStorage** (MVP data persistence)
- **Google Analytics (GA4)**

### Payments (Planned)
- Razorpay / Stripe

### Development Workflow
- **Lovable** – Initial frontend prototyping
- **Cursor** – Backend logic & feature development
- **Antigravity AI** – Final integration, debugging, and iteration

---

## 🧩 Architecture Overview

HOUSEMAX follows a **modern serverless architecture**:

- Frontend-heavy React application
- Supabase for authentication and database services
- Modular entity system for 3D assets
- Context-based state management (Auth, Cart, Theme)
- Clear separation between planning, shopping, and AI features

Detailed architecture, schemas, and user flows are documented in the `/docs` folder.

---

## 📸 Screenshots & Demo

> Screenshots and demo video will be added soon.

Planned visuals:
- Homepage
- 3D Room Planner
- Product Shop
- AI Design Assistant

---

## 🚀 Getting Started

### Prerequisites

- Node.js **v18+**
- npm
- Git

### Installation

```bash
git clone https://github.com/toufiq13/housemax-design-shop.git
cd housemax-design-shop
npm install
npm run dev
```


Run Locally

The application will be available at:
http://localhost:5173
⚠️ Environment variables are optional for demo usage.
The project includes default configurations for local testing.

📚 Documentation

All major design, planning, and testing documents are included in this repository under the /docs directory:

📄 Product Requirements Specification (PRS)

🧠 System Design Document

📊 Data Collection & Usage Plan

📘 Installation Guide & User Guide

🧪 Test Plan & Test Results

These documents describe the product vision, architecture, data strategy, and validation process in detail.

🔐 Data & Privacy (MVP)

Authentication handled via Supabase Auth

User profiles, cart, and orders stored in localStorage (MVP)

No real payment data is stored

Future production version will:

Migrate all data to Supabase PostgreSQL

Use PCI-compliant payment gateways

Apply stricter access controls

Refer to the Data Collection & Usage Plan in /docs for full details.

🛣️ Roadmap

Planned improvements and features:

 Full migration from localStorage to Supabase DB

 Razorpay / Stripe payment integration

 Admin dashboard for product & order management

 Enhanced AI personalization

 Mobile & tablet optimization

 Performance optimizations for large 3D scenes

🧪 Testing

Functional testing performed for:

3D assets

Pricing localization

Entity cleanup

All major features verified in local environment

Detailed test cases and results are available in the Test Plan & Results document.

👨‍💻 Author

This project was developed as a full-stack product MVP, combining modern frontend technologies, backend services, and AI-assisted development workflows.

📄 License

This project is currently intended for educational and demonstration purposes.
License details can be added if the project is released publicly or commercially.



