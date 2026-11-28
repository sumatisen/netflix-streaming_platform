from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import CuratedCollection, Genre, Title


def published_titles_queryset():
    """Return titles that are published and currently within their availability window."""
    now = timezone.now()
    return (
        Title.objects.filter(status=Title.STATUS_PUBLISHED)
        .filter(Q(available_from__isnull=True) | Q(available_from__lte=now))
        .filter(Q(available_until__isnull=True) | Q(available_until__gte=now))
        .prefetch_related("genres")
    )


def published_titles_for_profile(profile=None):
    """Apply server-side profile maturity and kids-mode restrictions."""
    qs = published_titles_queryset()
    if profile is not None:
        qs = qs.filter(maturity_rank__lte=profile.effective_max_maturity_rank())
    return qs


def get_accessible_title_or_raise(profile, slug: str):
    """Fetch a published available title and enforce profile maturity restrictions server-side."""
    title = get_object_or_404(published_titles_queryset(), slug=slug)
    if profile is not None and title.maturity_rank > profile.effective_max_maturity_rank():
        raise PermissionDenied("This title exceeds the active profile's maturity rating.")
    return title


def search_and_filter_titles(
    profile=None,
    query: str = "",
    kind: str = "",
    genre_slug: str = "",
    year: str = "",
    language: str = "",
    maturity: str = "",
    sort: str = "popular",
):
    qs = published_titles_for_profile(profile)
    if query:
        qs = qs.filter(
            Q(title__icontains=query)
            | Q(alternate_title__icontains=query)
            | Q(tagline__icontains=query)
            | Q(description__icontains=query)
            | Q(genres__name__icontains=query)
            | Q(credits__person__name__icontains=query)
        ).distinct()
    if kind in {Title.KIND_FILM, Title.KIND_SERIES}:
        qs = qs.filter(kind=kind)
    if genre_slug:
        qs = qs.filter(genres__slug=genre_slug)
    if year and year.isdigit():
        qs = qs.filter(release_year=int(year))
    if language:
        qs = qs.filter(language__iexact=language)
    if maturity:
        qs = qs.filter(maturity_rating__iexact=maturity)

    sort_map = {
        "popular": ["-popularity_score", "-release_year", "title"],
        "newest": ["-release_year", "-created_at", "title"],
        "title": ["title"],
        "runtime": ["-runtime_minutes", "title"],
    }
    return qs.order_by(*sort_map.get(sort, sort_map["popular"]))


def get_curated_collections_for_profile(profile=None):
    allowed_ids = set(published_titles_for_profile(profile).values_list("id", flat=True))
    collections = CuratedCollection.objects.filter(is_active=True).prefetch_related("titles__genres")
    rows = []
    for col in collections:
        items = [t for t in col.titles.all() if t.id in allowed_ids]
        if items:
            rows.append({"collection": col, "items": items})
    return rows


def get_genres_with_content(profile=None):
    qs = published_titles_for_profile(profile)
    return Genre.objects.filter(titles__in=qs).distinct().order_by("name")
