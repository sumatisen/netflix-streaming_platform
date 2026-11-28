# Netflix — Django Streaming Web Application

## 1. Project Title
**Netflix (Django Web Application Project)** — Multi-Page Streaming Entertainment Platform

## 2. Student Details
- **Student Name:** Gunj Tibrewala
- **Roll Number:** _Add your roll number here_
- **Section:** _Add your section here_

## 3. Project Objective
Build a multi-page, database-backed streaming entertainment web application using **only Django** (Django Templates, URL routing, views, ORM models, static files, HTML5/CSS3/Vanilla JS, and Django Authentication). The project demonstrates template inheritance (`base.html`), connected content pages, server-validated POST forms with CSRF protection, secure password hashing, multi-profile management, and real HTML5 MP4 video streaming.

## 4. Website Theme / Reference
- **Theme:** On-demand movie and TV series streaming service (**Netflix**).
- **Reference Inspiration:** Inspired by Netflix's dark cinema visual aesthetic (`#111111` / `#000000` canvas, signature `#E50914` red accent, tilted hero poster mosaic, curved glow divider, `NETFLIX ORIGINALS` tall poster row, `Trending Now` numbered Top 10 cards, and multi-row horizontal browse feed) and UI structure from `sidmulajkar/netflix-clone-using-react`, re-engineered 100% natively in Django without React or Node.js.

## 5. Features and Page Descriptions
1. **Home Page (`/` — `catalog:landing`):**
   - Tilted poster mosaic hero banner with quick-start email form linking directly to Sign Up (`?email=...`), plus links to Browse and the Featured Title.
   - **NETFLIX ORIGINALS** poster carousel, **Trending Now** numbered Top 10 row, **Browse by Genre** cards, **More Reasons to Join**, and interactive **FAQ** accordion.
2. **Browse Catalog (`/browse/`, `/films/`, `/series/`, `/genres/<slug>/`, `/search/`):**
   - Full-bleed Hero Banner with `▶ Play`, `ⓘ More Info`, and `+ My List` controls.
   - Horizontal scrollable rows (`Continue Watching`, `NETFLIX ORIGINALS`, `Top Rated & Recommended`, and Genre rows), search bar with keyboard-accessible autocomplete suggestions, filters, and pagination.
3. **Title Detail (`/titles/<slug>/`) & Video Player (`/watch/<slug>/`):**
   - Full synopsis, maturity rating, runtime, cast & director credits, season/episode selector for series, **Add / Remove from My List**, and direct **Play / Resume** trigger.
   - Real HTML5 video player backed by Django signed URLs (`TimestampSigner`), HTTP `206 Partial Content` byte-range streaming, WebVTT subtitles, playback speed, fullscreen, and Watch Progress saving.
4. **Plans, About & Contact (`/plans/`, `/billing/plans/`, `/support/`):**
   - Configurable streaming membership tiers (`Free Preview`, `Essential`, `Studio HD`, `Cinema 4K`), About overview, and server-validated Contact & Support form (`SupportInquiry`).
5. **Sign In (`/login/`, `/accounts/login/`) & Sign Up (`/signup/`, `/accounts/register/`) + Google Auth:**
   - Consistent shared header & footer from `base.html`, mutual cross-links between Sign In and Sign Up, Return to Home link, CSRF-protected POST validation, PBKDF2 password hashing, password reset flow, and **Google OAuth 2.0** (plus a clearly labeled local sandbox chooser when OAuth client keys are unset).

## 6. Navigation Flow
```text
Home (/) ──▶ Browse (/browse/) ──▶ Title Detail (/titles/<slug>/) ──▶ Video Player (/watch/<slug>/)
  │               │                        │
  ├──▶ Genre (/genres/<slug>/)             └──▶ My List (/lists/)
  ├──▶ Plans & About (/plans/) ──▶ Contact (/support/)
  └──▶ Sign In (/login/) ◀──▶ Sign Up (/signup/) ──▶ Profiles (/profiles/) ──▶ Browse (/browse/)
```
- Clicking the **NETFLIX** logo or **Home** in the header/footer returns to `/` from every page.

## 7. Technologies Used
- Python 3.13 & Django 6.1
- SQLite3 (development) / PostgreSQL-ready configuration (`config/settings/production.py`)
- Django Templates (`base.html` inheritance, `{% url %}`, `{% static %}`, `{% csrf_token %}`)
- HTML5, CSS3 (`tokens.css`, `motion.css`, `aura.css`), Vanilla JavaScript (`aura.js`, `player.js`)
- Pillow & FFmpeg (locally generated original cinema posters, backdrops, H.264/AAC MP4 videos, and WebVTT captions)

## 8. Django Project Structure
```text
netflix-streaming_platform/
├── manage.py
├── config/
│   ├── urls.py
│   └── settings/ (base.py, development.py, production.py, test.py)
├── apps/
│   ├── core/          # Middleware, security headers, rate limit, health, seed command
│   ├── accounts/      # Custom User model, auth, Google OAuth, password reset, privacy
│   ├── profiles/      # Viewer profiles, Kids Mode maturity restrictions
│   ├── catalog/       # Titles, Genres, Seasons, Episodes, MediaAssets, Search
│   ├── playback/      # Signed 206 streaming, subtitles, progress & history
│   ├── watchlist/     # Persistent My List & custom Collections
│   ├── subscriptions/ # Plans, sandbox checkout, signed HMAC webhooks
│   ├── recommendations/
│   ├── support/       # Contact & help center inquiries
│   └── audit/         # Staff Operations Console & AuditEvent log
├── templates/         # Shared base.html + per-app child templates
├── static/            # CSS tokens/motion/styles, JS, SVG icon, generated posters/backdrops
├── media/             # Generated sample MP4 streams & WebVTT subtitles
└── tests/             # End-to-end Django acceptance test suite
```

## 9. How to Run the Project
1. Install dependencies:
   ```bash
   pip install -r requirements/development.txt
   ```
2. Run database migrations and seed sample catalog & media assets:
   ```bash
   python3 manage.py migrate
   python3 manage.py seed_aura_platform
   ```
3. Run automated tests:
   ```bash
   python3 manage.py test --settings=config.settings.test -v 2
   ```
4. Start the Django development server:
   ```bash
   python3 manage.py runserver
   ```
5. Open **http://127.0.0.1:8000/** in your browser.
   - Local demo viewer account (`DEBUG=True` only): `viewer@auracinema.example` / `AuraDemo123!`
   - Local demo staff editor (`DEBUG=True` only): `editor@auracinema.example` / `AuraStaff123!`

## 10. Screenshots
_Capture screenshots of Home (`/`), Browse (`/browse/`), Title Detail (`/titles/meridian-signal/`), Player (`/watch/meridian-signal/`), Plans & About (`/plans/`), Sign In (`/login/`), and Sign Up (`/signup/`) from http://127.0.0.1:8000/ for final submission._

## 11. Known Limitations / Future Improvements
- Development runs on SQLite and console email backend by default; production (`config.settings.production`) uses PostgreSQL, SMTP, and HTTPS.
- Sample streams are locally generated procedural MP4 clips; real licensed HLS/MP4 media and live Stripe/Google OAuth credentials can be plugged in via `.env` and `/staff/`.
