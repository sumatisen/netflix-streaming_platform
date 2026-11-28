from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from apps.playback.models import WatchProgress
from apps.profiles.services import get_active_profile
from apps.recommendations.services import get_recommended_titles
from apps.subscriptions.models import Plan
from apps.watchlist.models import WatchlistItem

from .models import Genre, Title
from .selectors import (
    get_accessible_title_or_raise,
    get_curated_collections_for_profile,
    get_genres_with_content,
    published_titles_for_profile,
    search_and_filter_titles,
)

JOIN_REASONS = [
    {
        "title": "Enjoy on your TV",
        "description": "Watch on Smart TVs, PlayStation, Xbox, Chromecast, Apple TV, Blu-ray players and more.",
        "icon": "tv",
    },
    {
        "title": "Download your shows to watch offline",
        "description": "Save your favourites easily and always have something to watch.",
        "icon": "download",
    },
    {
        "title": "Watch everywhere",
        "description": "Stream unlimited movies and TV shows on your phone, tablet, laptop, and TV.",
        "icon": "telescope",
    },
    {
        "title": "Create profiles for kids",
        "description": "Send kids on adventures with their favourite characters in a space made just for them.",
        "icon": "kids",
    },
]

FAQ_ITEMS = [
    {
        "question": "What is Netflix?",
        "answer": (
            "Netflix is a streaming service offering a curated library of series, feature films, documentaries, "
            "and animation across web browsers, smart TVs, and mobile devices."
        ),
    },
    {
        "question": "How much does Netflix cost?",
        "answer": (
            "Choose flexible plans starting from Free Preview, Essential ($7.99/mo), Studio HD ($13.99/mo), "
            "or Cinema 4K ($19.99/mo) with zero hidden fees."
        ),
    },
    {
        "question": "Where can I watch?",
        "answer": (
            "Sign in with your account on any browser to browse, save titles to My List, and stream video "
            "with subtitles and automatic resume tracking."
        ),
    },
    {
        "question": "How do I cancel or switch profiles?",
        "answer": (
            "Manage profiles, Kids Mode restrictions, and membership settings anytime from Account Settings "
            "with zero cancellation penalties."
        ),
    },
]


def landing_view(request):
    """Netflix-inspired public landing page at root URL (/)."""
    profile = get_active_profile(request)
    public_titles = list(published_titles_for_profile(profile).order_by("-popularity_score")[:12])
    featured = next((t for t in public_titles if t.is_featured), public_titles[0] if public_titles else None)
    trending = public_titles[:10]
    mosaic_titles = (public_titles * 3)[:24] if public_titles else []
    genres = list(get_genres_with_content(profile))
    plans = Plan.objects.filter(is_active=True).order_by("price_cents")

    return render(
        request,
        "catalog/landing.html",
        {
            "featured": featured,
            "trending_titles": trending,
            "originals": public_titles[:8],
            "mosaic_titles": mosaic_titles,
            "genres": genres,
            "join_reasons": JOIN_REASONS,
            "faqs": FAQ_ITEMS,
            "plans": plans,
            "is_landing": True,
        },
    )


def browse_view(request):
    """Netflix-inspired Browse catalog with Hero Banner, Originals row, Continue Watching & Genre rails."""
    profile = get_active_profile(request)
    accessible_qs = published_titles_for_profile(profile)
    heroes = list(accessible_qs.filter(is_featured=True)[:4]) or list(accessible_qs[:3])

    continue_watching = []
    watchlist_ids = set()
    if profile is not None:
        continue_watching = list(
            WatchProgress.objects.select_related("title", "episode")
            .filter(
                profile=profile,
                completed=False,
                position_seconds__gt=0.5,
                title__in=accessible_qs,
            )
            .order_by("-updated_at")[:10]
        )
        watchlist_ids = set(WatchlistItem.objects.filter(profile=profile).values_list("title_id", flat=True))

    originals = list(accessible_qs.order_by("-popularity_score")[:10])
    recommended = get_recommended_titles(profile, accessible_qs, limit=10)
    recently_added = list(accessible_qs.order_by("-created_at", "-release_year")[:10])
    curated_rows = get_curated_collections_for_profile(profile)

    genre_rows = []
    for genre in get_genres_with_content(profile):
        items = list(accessible_qs.filter(genres=genre)[:10])
        if items:
            genre_rows.append({"genre": genre, "items": items})

    return render(
        request,
        "catalog/browse.html",
        {
            "heroes": heroes,
            "originals": originals,
            "continue_watching": continue_watching,
            "recommended": recommended,
            "recently_added": recently_added,
            "curated_rows": curated_rows,
            "genre_rows": genre_rows,
            "genres": get_genres_with_content(profile),
            "watchlist_ids": watchlist_ids,
        },
    )


def kind_browse_view(request, kind: str):
    profile = get_active_profile(request)
    qs = search_and_filter_titles(profile=profile, kind=kind)
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    watchlist_ids = (
        set(WatchlistItem.objects.filter(profile=profile).values_list("title_id", flat=True))
        if profile
        else set()
    )
    return render(
        request,
        "catalog/grid.html",
        {
            "page_title": "Movies" if kind == Title.KIND_FILM else "TV Shows",
            "page_obj": page_obj,
            "watchlist_ids": watchlist_ids,
            "active_kind": kind,
        },
    )


def genre_detail_view(request, slug: str):
    profile = get_active_profile(request)
    genre = get_object_or_404(Genre, slug=slug)
    qs = search_and_filter_titles(profile=profile, genre_slug=genre.slug)
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    watchlist_ids = (
        set(WatchlistItem.objects.filter(profile=profile).values_list("title_id", flat=True))
        if profile
        else set()
    )
    return render(
        request,
        "catalog/grid.html",
        {
            "page_title": genre.name,
            "page_subtitle": genre.description,
            "page_obj": page_obj,
            "watchlist_ids": watchlist_ids,
            "active_genre": genre,
        },
    )


def search_view(request):
    profile = get_active_profile(request)
    query = request.GET.get("q", "").strip()
    kind = request.GET.get("kind", "").strip()
    genre_slug = request.GET.get("genre", "").strip()
    year = request.GET.get("year", "").strip()
    language = request.GET.get("language", "").strip()
    maturity = request.GET.get("maturity", "").strip()
    sort = request.GET.get("sort", "popular").strip()

    qs = search_and_filter_titles(
        profile=profile,
        query=query,
        kind=kind,
        genre_slug=genre_slug,
        year=year,
        language=language,
        maturity=maturity,
        sort=sort,
    )
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    watchlist_ids = (
        set(WatchlistItem.objects.filter(profile=profile).values_list("title_id", flat=True))
        if profile
        else set()
    )
    base_qs = published_titles_for_profile(profile)

    return render(
        request,
        "catalog/search.html",
        {
            "page_obj": page_obj,
            "query": query,
            "selected_kind": kind,
            "selected_genre": genre_slug,
            "selected_year": year,
            "selected_language": language,
            "selected_maturity": maturity,
            "selected_sort": sort,
            "genres": get_genres_with_content(profile),
            "years": sorted(set(base_qs.values_list("release_year", flat=True)), reverse=True),
            "languages": sorted(set(base_qs.values_list("language", flat=True))),
            "maturities": sorted(set(base_qs.values_list("maturity_rating", flat=True))),
            "watchlist_ids": watchlist_ids,
        },
    )


def search_suggest_api(request):
    profile = get_active_profile(request)
    q = request.GET.get("q", "").strip()
    if not q:
        return JsonResponse({"results": []})
    items = search_and_filter_titles(profile=profile, query=q)[:6]
    return JsonResponse(
        {
            "results": [
                {
                    "title": item.title,
                    "kind": item.get_kind_display(),
                    "year": item.release_year,
                    "maturity": item.maturity_rating,
                    "url": reverse("catalog:detail", kwargs={"slug": item.slug}),
                }
                for item in items
            ]
        }
    )


def title_detail_view(request, slug: str):
    profile = get_active_profile(request)
    title = get_accessible_title_or_raise(profile, slug)
    in_watchlist = WatchlistItem.objects.filter(profile=profile, title=title).exists() if profile else False
    credits = list(title.credits.select_related("person").all())
    cast = [c for c in credits if c.role == "cast"]
    crew = [c for c in credits if c.role != "cast"]
    has_playable_media = title.media_assets.filter(is_active=True).exists()

    seasons = list(title.seasons.prefetch_related("episodes").all()) if title.kind == Title.KIND_SERIES else []
    selected_season_num = request.GET.get("season")
    selected_season = None
    if seasons:
        if selected_season_num and selected_season_num.isdigit():
            selected_season = next((s for s in seasons if s.season_number == int(selected_season_num)), None)
        if not selected_season:
            selected_season = seasons[0]

    episodes = []
    if selected_season:
        episodes = list(selected_season.episodes.filter(is_published=True).order_by("episode_number"))

    resume_progress = (
        WatchProgress.objects.filter(profile=profile, title=title, completed=False).order_by("-updated_at").first()
        if profile
        else None
    )
    related = list(
        published_titles_for_profile(profile)
        .filter(genres__in=title.genres.all())
        .exclude(pk=title.pk)
        .distinct()[:4]
    )

    return render(
        request,
        "catalog/detail.html",
        {
            "title": title,
            "in_watchlist": in_watchlist,
            "cast": cast,
            "crew": crew,
            "has_playable_media": has_playable_media,
            "seasons": seasons,
            "selected_season": selected_season,
            "episodes": episodes,
            "resume_progress": resume_progress,
            "related": related,
        },
    )
