from django.db import models

from apps.catalog.models import Episode, Title
from apps.profiles.models import ViewerProfile


class WatchProgress(models.Model):
    """Stores profile-scoped resume position and completion threshold state."""

    profile = models.ForeignKey(ViewerProfile, on_delete=models.CASCADE, related_name="watch_progress")
    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="watch_progress")
    episode = models.ForeignKey(Episode, on_delete=models.SET_NULL, null=True, blank=True, related_name="watch_progress")
    position_seconds = models.FloatField(default=0.0)
    duration_seconds = models.FloatField(default=18.0)
    completed = models.BooleanField(default=False)
    last_client_ts = models.BigIntegerField(default=0)
    last_watched_at = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        unique_together = ("profile", "title", "episode")
        indexes = [models.Index(fields=["profile", "completed", "-updated_at"])]

    @property
    def percent_watched(self) -> int:
        if self.duration_seconds <= 0:
            return 0
        return max(1, min(100, int((self.position_seconds / self.duration_seconds) * 100)))

    def __str__(self) -> str:
        return f"{self.profile.name} -> {self.title.title} ({self.position_seconds:.1f}s)"


class WatchHistory(models.Model):
    """Profile-scoped viewing log visible in Watch History and removable for privacy."""

    profile = models.ForeignKey(ViewerProfile, on_delete=models.CASCADE, related_name="watch_history")
    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="watch_history")
    episode = models.ForeignKey(Episode, on_delete=models.SET_NULL, null=True, blank=True)
    watched_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-watched_at"]
        unique_together = ("profile", "title", "episode")
        verbose_name_plural = "Watch history"

    def __str__(self) -> str:
        return f"{self.profile.name} watched {self.title.title}"
