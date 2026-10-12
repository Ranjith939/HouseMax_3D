# HOUSEMAX audit and page inventory

This document records the Phase 1–2 audit done before the website expansion, the decisions it led to, and
what remains open. It sits alongside the original [migration plan](DJANGO_MIGRATION_PLAN.md) and the
[3D asset guide](3D_ASSETS.md).

## 1. How the audit was done

* **Live site** (`house-max-mu.vercel.app`): could not be opened from the build environment (outbound
  traffic to it is blocked by the network policy). It is deployed from this repository's React app (`src/`),
  so the audit used that source instead: `App.tsx` routes, pages, components, `index.css`/`tailwind.config.ts`
  tokens, contexts and Supabase schema.
* **Django app** (the active codebase on `main`): every route, model, template and test was reviewed and run
  locally against PostgreSQL 16.

## 2. Existing visual identity (kept)

| Element | Source | Kept as |
|---|---|---|
| Palette | `src/index.css` HSL tokens: terracotta primary `12 76% 61%`, sage secondary, warm ivory background, dark espresso dark mode | Same tokens in `assets/source.css`; light-mode primary deepened to `12 62% 46%` so buttons and links pass WCAG AA (5.0:1 vs 3.1:1) |
| Logo | `HOUSEMAX` wordmark, primary→secondary gradient | Unchanged |
| Typography | System sans (Inter-like via shadcn) | Inter for text, Fraunces (self-hosted variable) for display headings |
| Components | shadcn buttons, cards, badges, dark-mode toggle, cart drawer, AI chat bubble | Same patterns; added `chip`, `swatch-btn`, `eyebrow`, `display-*`, `link-arrow` |
| Homepage | Hero → "Everything you need" features → recommendations → professional design → CTA → consultation dialog | All preserved. The 3D scroll story is inserted after the hero; the unsupported "Join thousands of homeowners" line was reworded |

## 3. Route inventory

### Existing before this work

| Route | Purpose | Status |
|---|---|---|
| `/` | Home | Kept; 3D story added below the hero |
| `/shop`, `/shop/<id>`, `/search` | Catalogue, product, smart search | Kept; product pages show dimensions/material/colour when filled in, plus Product JSON-LD |
| `/planner`, `/planner/view` | Blueprint3D floor planner and viewer, saved plans | Kept (fixed import map earlier) |
| `/auth/*`, `/profile` | Accounts | Kept |
| `/payment*`, `/orders*` | Checkout (Stripe or demo) and orders | Kept; customers now get an emailed receipt |
| `/consultation` | Design consultation form | Kept |
| `/admin/*` | Staff dashboard | Kept; **Enquiries** tab added |
| `/api/ai-chat`, `/api/recommendations` | AI assistant, recommendations | Kept |

### Requested pages mapped onto the app

| Brief | Decision | Route |
|---|---|---|
| A. Interior Design Gallery | New. Browses project images (room, style, home type, search, sort, lightbox, save) | `/gallery` |
| B. AI Interior Design Studio | New. Upload → room → style → customise → generate → review → save | `/studio`, `/studio/new`, `/studio/<id>` |
| C. Interactive 3D Explorer | New (distinct from the existing floor *planner*) | `/explore-3d` |
| D. Interior Design Projects | New, with detail pages | `/projects`, `/projects/<slug>` |
| E. Furniture & Materials Explorer | New materials library; furniture collections reuse the real catalogue | `/materials` |
| F. About | New | `/about` |
| G. Contact & Consultation | New contact form; links to the existing consultation booking rather than duplicating it | `/contact` |
| H. User Dashboard | New; aggregates the user's own designs, saved interiors, plans, favourites, recent projects, orders and enquiries | `/dashboard` |
| Signature scroll experience | Placed on the homepage (as the homepage brief asks) instead of a separate duplicate page | `/` |

No routes were removed or duplicated. Navigation: grouped menus (Inspiration, Design, Shop) plus About and
Contact, a "Start your design" call to action, and account items (Dashboard, Orders, Account settings, Admin
for staff) that appear only when signed in. The footer mirrors the same structure from one definition
(`marketing/navigation.py`), and a test checks every navigation destination returns 200.

## 4. Improvements made across the codebase

* **Configuration:** the Django half of `.env` on `main` had been appended as UTF-16 (PowerShell `>>`), so Django
  could not read any of it. It was converted to UTF-8 with identical content.
* **Accessibility:** skip link, visible `:focus-visible` rings, AA-contrast primary, `aria-expanded`/Escape on
  menus, labelled controls throughout, keyboard-operable explorer (object list buttons, presets, zoom), before/after
  sliders driven by a range input, reduced-motion fallbacks for the story and reveals.
* **Security and privacy:** Permissions-Policy header; studio uploads are re-encoded with EXIF (including GPS)
  removed and served only to their owner through authenticated views; the dev render page is DEBUG-only;
  enquiry and consultation forms have honeypots and rate limits.
* **SEO:** sitemap covers the new pages and every project; Product structured data on product pages.
* **Honesty rules:** concept projects are labelled as such; the studio never shows a simulated result; the contact
  form only confirms after the enquiry is saved; contact details and social links appear only when configured;
  product dimensions/material/colour are blank until staff enter them.

## 5. Known limitations and what they need

| Item | Status | Needs |
|---|---|---|
| AI generation in the studio | Implemented against OpenAI image editing (`gpt-image-1`); not exercised live here (no key in this environment). Tests cover success and failure with a mocked client | `OPENAI_API_KEY` in production; for scale, move the background thread to a task queue (Celery/RQ) |
| Uploaded media in production | Stored on local disk under `MEDIA_ROOT` | Persistent storage (S3/R2 via `django-storages`) on platforms with ephemeral disks |
| Stripe live payments | Unchanged from before; demo mode without keys | Stripe keys + webhook |
| Contact details / social links | Not shown (none were known) | `CONTACT_*` and `SOCIAL_*` env vars |
| Enquiry emails | Sent to `MANAGERS` if configured | `MANAGERS` + a real `EMAIL_URL` |
| Live-site visual check | Not possible from the build environment | Compare the deployed Django site with the Vercel React site after deploy |
| Secrets in git | `.env` (Supabase, OpenAI, Stripe test keys, Django secret, database URL) is committed | Rotate those keys and remove `.env` from the repository |

## 6. Repository clean-up

The legacy React/Vite app (`src/`, `package.json`, Vite/TypeScript/Tailwind configs), its Supabase project
(`supabase/`), the `Document Files/` folder, the duplicate Blueprint3D download (`unzipped_bp3d/`), the unused
built bundle in `public/assets/`, the old planner wrapper pages and Blueprint3D example pages, and empty stray
files were removed. The repository now contains only the Django app and the assets it serves; everything removed
remains in git history. The Vercel deployment built the React app, so the site must now be hosted on a Python
platform (the included `Dockerfile` works on Render, Railway or Fly.io).
