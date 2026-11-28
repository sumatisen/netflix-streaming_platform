from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .security import safe_next_url


def health_check(request):
    """Health check verifying database connectivity and cache responsiveness."""
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        db_ok = False

    cache_ok = True
    try:
        cache.set("aura_health_probe", "ok", timeout=10)
        cache_ok = cache.get("aura_health_probe") == "ok"
    except Exception:
        cache_ok = False

    status_code = 200 if (db_ok and cache_ok) else 503
    return JsonResponse(
        {
            "status": "ok" if status_code == 200 else "degraded",
            "database": db_ok,
            "cache": cache_ok,
            "request_id": getattr(request, "request_id", "-"),
        },
        status=status_code,
    )


def legal_page(request, doc_type: str):
    """Render Privacy, Terms, or Accessibility information."""
    docs = {
        "privacy": {
            "title": "Privacy Policy",
            "eyebrow": "PRIVACY & DATA GOVERNANCE",
            "summary": "How Aura Cinema stores profile watch progress, respects privacy, and allows full data export or deletion.",
            "sections": [
                ("Data Minimization", "Aura Cinema collects only the account email, viewer profile settings, watchlist items, and playback timestamps needed to deliver streaming and resume functionality."),
                ("Your Controls", "From Account Settings you can clear profile watch history, export your account data in JSON format, or permanently delete your account."),
                ("Cookies & Sessions", "Sessions use HTTP-only cookies with SameSite protection and strict CSRF validation. No covert fingerprinting is performed."),
            ],
        },
        "terms": {
            "title": "Terms of Use",
            "eyebrow": "LEGAL",
            "summary": "Guidelines for streaming licensed and original cinema titles on Aura Cinema.",
            "sections": [
                ("Authorized Streaming", "Playback access is granted per active profile subject to maturity restrictions and plan entitlements."),
                ("Content Rights", "All demonstration media assets are original procedural or public-domain/CC0 works properly attributed in our ingestion registry."),
            ],
        },
        "accessibility": {
            "title": "Accessibility Statement",
            "eyebrow": "INCLUSIVE DESIGN",
            "summary": "Built for WCAG 2.2 AA compliance across keyboard, screen reader, and reduced-motion workflows.",
            "sections": [
                ("Keyboard & Focus", "Every carousel, dialog, filter, and video player control supports keyboard navigation with visible focus indicators and focus trapping inside modals."),
                ("Reduced Motion", "Aura automatically disables spatial transitions, auto-rotating heroes, and shimmer animations when prefers-reduced-motion is enabled or toggled in your profile."),
            ],
        },
    }
    doc = docs.get(doc_type, docs["privacy"])
    return render(request, "core/legal.html", {"doc": doc})


@require_POST
def toggle_theme(request):
    """Switch between dark cinematic and high-contrast light appearance."""
    current = request.session.get("ui_theme", "dark")
    request.session["ui_theme"] = "light" if current == "dark" else "dark"
    return redirect(safe_next_url(request, "/browse/"))
