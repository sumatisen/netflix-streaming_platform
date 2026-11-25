# Netflix — Django Streaming Web Application

## 1. Project Title
**Netflix (Django Project)** — Multi-Page Streaming Entertainment Web Application

## 2. Student Details
- **Student Name:** Gunj Tibrewala
- **Roll Number:** _Add your roll number here_
- **Section:** _Add your section here_

## 3. Project Objective
Build a multi-page Django web application inspired by Netflix using Django templates, URL routing, function-based views, relational models, static files (CSS, JavaScript, SVG artwork), and server-validated HTML forms with Django authentication.

## 4. Website Theme / Reference
- **Theme:** On-demand movie and series streaming platform (**Netflix**).
- **Reference Inspiration:** Inspired by Netflix's dark-mode visual hierarchy, hero banner, numbered trending cards, genre rows, and FAQ layout using custom local SVG poster assets.

## 5. Features and Page Descriptions
1. **Home Page (`/`, `home`):**
   - Full-bleed hero banner with quick-start email form linking directly to Sign Up (`?email=...`).
   - Horizontal **Trending Now** ranked poster carousel linking each poster to its Title Detail page.
   - **Browse by Genre** grid linking directly into filtered Browse results.
   - **More Reasons to Join** feature cards and interactive **FAQ** accordion.
2. **Browse Catalog (`/browse/`, `browse`):**
   - Search bar (`?q=...`), Genre filter pills (`?genre=...`), Format filters (`Movie` / `Series`), and **My List** (`?mylist=1`).
   - Responsive poster card grid with match percentages, release year, maturity rating, watchlist toggle, and links to Title Details.
3. **Title Detail (`/title/<slug>/`, `detail`):**
   - Full title synopsis, director/creator, cast, maturity rating, runtime/seasons, interactive **Watch Preview** modal, **Add / Remove from My List** toggle, and **More Like This** recommendations.
4. **Plans, About & Contact (`/plans/`, `plans`):**
   - Three membership tiers (`Basic with Ads`, `Standard`, `Premium 4K`) with direct Sign Up plan selection (`?plan=...`).
   - About Netflix & Privacy/Security overview.
   - Server-validated **Contact & Support** form stored in `ContactInquiry`.
5. **Sign In (`/login/`, `login`) & Sign Up (`/signup/`, `signup`):**
   - Built on Django's authentication system (`django.contrib.auth`).
   - Sign Up validates all required fields, email format, unique username/email, password length, and matching confirm password, storing passwords hashed via PBKDF2 (`User.objects.create_user`).
   - Sign In accepts either username or email + password, with CSRF protection and clear error/success messages.

## 6. Navigation Flow
- `Home (/)` → click any Trending poster → `Title Detail (/title/<slug>/)`
- `Home (/)` → click Genre card or **Explore Catalog** → `Browse (/browse/)` → click title card → `Title Detail (/title/<slug>/)`
- `Home (/)` → **View Plans & About** → `Plans & About (/plans/)` → **Select Plan** → `Sign Up (/signup/?plan=...)`
- `Header` → `Sign In (/login/)` ↔ `Sign Up (/signup/)` ↔ `Home (/)`
- Consistent header & footer appear on every page via `templates/base.html`.

## 7. Technologies Used
- Python 3 / Django 6.1
- SQLite3 (`db.sqlite3`)
- Django Templates (`base.html` inheritance, `{% url %}`, `{% static %}`, `{% csrf_token %}`)
- HTML5, CSS3 (Flexbox & CSS Grid, responsive breakpoints), Vanilla JavaScript, Custom SVG Artwork

## 8. Django Project Structure
```text
netflix/
├── manage.py
├── db.sqlite3
├── README.md
├── netflix/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── netflix_app/
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   └── migrations/
│       ├── 0001_initial.py
│       └── 0002_seed_catalog.py
├── static/
│   ├── css/
│   │   ├── home.css
│   │   └── style.css
│   ├── images/
│   │   ├── hero-bg.svg
│   │   └── poster_1.svg ... poster_10.svg
│   └── js/
│       └── main.js
└── templates/
    ├── base.html
    ├── home.html
    ├── browse.html
    ├── detail.html
    ├── plans.html
    ├── login.html
    └── signup.html
```

## 9. How to Run the Project
1. Activate the virtual environment:
   ```bash
   source ../myenv/bin/activate
   ```
2. Apply database migrations (includes automatic catalog seeding):
   ```bash
   python manage.py migrate
   ```
3. Run the automated test suite:
   ```bash
   python manage.py test
   ```
4. Start the Django development server:
   ```bash
   python manage.py runserver
   ```
5. Open `http://127.0.0.1:8000/` in your browser.

## 10. Screenshots
_Add screenshots of Home, Browse, Title Detail, Plans & About, Login, and Sign Up pages before final submission._

## 11. Known Limitations / Future Improvements
- Video playback uses an interactive preview modal rather than streaming licensed MP4/HLS video files.
- Future enhancements could include multi-profile switching, user reviews/ratings, and personalized recommendations.

