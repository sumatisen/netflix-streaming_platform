from django.db import models

from apps.catalog.models import Title
from apps.profiles.models import ViewerProfile


class WatchlistItem(models.Model):
    """Profile-scoped persistent My List item with uniqueness constraint."""

    profile = models.ForeignKey(ViewerProfile, on_delete=models.CASCADE, related_name="watchlist_items")
    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="watchlisted_by")
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-added_at"]
        unique_together = ("profile", "title")

    def __str__(self) -> str:
        return f"{self.profile.name} -> {self.title.title}"


class Collection(models.Model):
    """User-defined personal collection scoped to a profile."""

    profile = models.ForeignKey(ViewerProfile, on_delete=models.CASCADE, related_name="collections")
    name = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("profile", "name")

    def __str__(self) -> str:
        return f"{self.profile.name}: {self.name}"


class CollectionItem(models.Model):
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name="items")
    title = models.ForeignKey(Title, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "-added_at"]
        unique_together = ("collection", "title")
