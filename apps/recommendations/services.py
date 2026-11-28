from apps.playback.models import WatchHistory
from apps.watchlist.models import WatchlistItem


def get_recommended_titles(profile, accessible_qs, limit: int = 10):
    """Recommend titles matching profile's watched/saved genres while obeying maturity filters."""
    if profile is None:
        return list(accessible_qs.order_by("-popularity_score")[:limit])

    history_ids = list(WatchHistory.objects.filter(profile=profile).values_list("title_id", flat=True))
    watchlist_ids = list(WatchlistItem.objects.filter(profile=profile).values_list("title_id", flat=True))
    seed_ids = set(history_ids + watchlist_ids)

    if seed_ids:
        preferred_genres = list(
            accessible_qs.filter(id__in=seed_ids).values_list("genres__id", flat=True).distinct()
        )
        recs = list(
            accessible_qs.filter(genres__id__in=preferred_genres)
            .exclude(id__in=history_ids)
            .distinct()
            .order_by("-popularity_score")[:limit]
        )
        if len(recs) >= 4:
            return recs

    return list(accessible_qs.order_by("-popularity_score", "-release_year")[:limit])
