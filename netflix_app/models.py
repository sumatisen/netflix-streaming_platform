from django.conf import settings
from django.db import models


class MediaTitle(models.Model):
    """Streaming catalog title (movie or series) displayed across Netflix."""

    TYPE_MOVIE = "Movie"
    TYPE_SERIES = "Series"
    MEDIA_TYPE_CHOICES = [
        (TYPE_MOVIE, "Movie"),
        (TYPE_SERIES, "Series"),
    ]

    title = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    tagline = models.CharField(max_length=200)
    description = models.TextField()
    genre = models.CharField(max_length=40)
    media_type = models.CharField(max_length=20, choices=MEDIA_TYPE_CHOICES)
    release_year = models.PositiveIntegerField()
    maturity_rating = models.CharField(max_length=16)
    duration_label = models.CharField(max_length=40)
    match_score = models.PositiveIntegerField(default=95)
    cast = models.CharField(max_length=255)
    creator = models.CharField(max_length=120)
    poster_image = models.CharField(max_length=120)
    is_featured = models.BooleanField(default=False)
    trending_rank = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["trending_rank", "title"]

    def __str__(self) -> str:
        return f"{self.title} ({self.release_year})"


class WatchlistItem(models.Model):
    """Tracks titles saved to a user's or guest session's watchlist."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="watchlist_items",
    )
    session_key = models.CharField(max_length=64, blank=True, default="")
    media_title = models.ForeignKey(
        MediaTitle,
        on_delete=models.CASCADE,
        related_name="watchlisted_by",
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-added_at"]

    def __str__(self) -> str:
        owner = self.user.username if self.user else f"session:{self.session_key[:8]}"
        return f"{owner} -> {self.media_title.title}"


class ContactInquiry(models.Model):
    """Stores support or feedback inquiries submitted on the Plans & About page."""

    name = models.CharField(max_length=100)
    email = models.EmailField()
    topic = models.CharField(max_length=80)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Contact inquiries"

    def __str__(self) -> str:
        return f"{self.name} - {self.topic}"
