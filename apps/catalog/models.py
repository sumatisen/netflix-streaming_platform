from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.profiles.models import MATURITY_RANKS


class Genre(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)
    description = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Person(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    bio = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Title(models.Model):
    """Film or Series with publication lifecycle, availability window, and maturity rank."""

    KIND_FILM = "film"
    KIND_SERIES = "series"
    KIND_CHOICES = [(KIND_FILM, "Film"), (KIND_SERIES, "Series")]

    STATUS_DRAFT = "draft"
    STATUS_SCHEDULED = "scheduled"
    STATUS_PUBLISHED = "published"
    STATUS_UNAVAILABLE = "unavailable"
    STATUS_ARCHIVED = "archived"
    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_SCHEDULED, "Scheduled"),
        (STATUS_PUBLISHED, "Published"),
        (STATUS_UNAVAILABLE, "Unavailable"),
        (STATUS_ARCHIVED, "Archived"),
    ]

    title = models.CharField(max_length=140)
    alternate_title = models.CharField(max_length=140, blank=True, default="")
    slug = models.SlugField(unique=True)
    tagline = models.CharField(max_length=220)
    description = models.TextField()
    kind = models.CharField(max_length=16, choices=KIND_CHOICES, default=KIND_FILM)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    available_from = models.DateTimeField(null=True, blank=True)
    available_until = models.DateTimeField(null=True, blank=True)
    release_year = models.PositiveIntegerField(db_index=True)
    maturity_rating = models.CharField(max_length=16, default="PG-13")
    maturity_rank = models.PositiveIntegerField(default=40, db_index=True)
    runtime_minutes = models.PositiveIntegerField(default=105)
    language = models.CharField(max_length=40, default="English", db_index=True)
    poster_image = models.CharField(max_length=180)
    backdrop_image = models.CharField(max_length=180, blank=True, default="")
    trailer_url = models.URLField(blank=True, default="")
    is_featured = models.BooleanField(default=False, db_index=True)
    popularity_score = models.PositiveIntegerField(default=80, db_index=True)
    genres = models.ManyToManyField(Genre, through="TitleGenre", related_name="titles")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-popularity_score", "-release_year", "title"]
        indexes = [
            models.Index(fields=["status", "kind", "maturity_rank"]),
            models.Index(fields=["status", "available_from", "available_until"]),
        ]

    def clean(self):
        if self.available_from and self.available_until and self.available_until <= self.available_from:
            raise ValidationError("Availability end time must be after availability start time.")

    def save(self, *args, **kwargs):
        self.maturity_rank = MATURITY_RANKS.get(self.maturity_rating, 80)
        super().save(*args, **kwargs)

    @property
    def is_currently_available(self) -> bool:
        if self.status != self.STATUS_PUBLISHED:
            return False
        now = timezone.now()
        if self.available_from and self.available_from > now:
            return False
        if self.available_until and self.available_until < now:
            return False
        return True

    def __str__(self) -> str:
        return f"{self.title} ({self.release_year})"


class TitleGenre(models.Model):
    title = models.ForeignKey(Title, on_delete=models.CASCADE)
    genre = models.ForeignKey(Genre, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("title", "genre")


class Credit(models.Model):
    ROLE_CAST = "cast"
    ROLE_DIRECTOR = "director"
    ROLE_CREATOR = "creator"
    ROLE_CHOICES = [(ROLE_CAST, "Cast"), (ROLE_DIRECTOR, "Director"), (ROLE_CREATOR, "Creator")]

    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="credits")
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="credits")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_CAST)
    character_name = models.CharField(max_length=100, blank=True, default="")
    billing_order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["billing_order", "id"]


class Season(models.Model):
    series = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="seasons")
    season_number = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=120, blank=True, default="")
    synopsis = models.TextField(blank=True, default="")
    release_year = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["season_number"]
        unique_together = ("series", "season_number")

    def __str__(self) -> str:
        return f"{self.series.title} — Season {self.season_number}"


class Episode(models.Model):
    series = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="episodes")
    season = models.ForeignKey(Season, on_delete=models.CASCADE, related_name="episodes")
    episode_number = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=140)
    synopsis = models.TextField()
    duration_minutes = models.PositiveIntegerField(default=44)
    runtime_seconds = models.PositiveIntegerField(default=18)
    thumbnail_image = models.CharField(max_length=180, blank=True, default="")
    intro_start_sec = models.PositiveIntegerField(default=2)
    intro_end_sec = models.PositiveIntegerField(default=7)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["season__season_number", "episode_number"]
        unique_together = ("season", "episode_number")

    def __str__(self) -> str:
        return f"{self.series.title} S{self.season.season_number:02d}E{self.episode_number:02d} - {self.title}"


class CuratedCollection(models.Model):
    title = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True, default="")
    titles = models.ManyToManyField(Title, related_name="curated_collections", blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["display_order", "title"]

    def __str__(self) -> str:
        return self.title


class MediaAsset(models.Model):
    """Registered lawful media source (MP4 or HLS) with licensing provenance."""

    TYPE_MP4 = "mp4"
    TYPE_HLS = "hls"
    TYPE_CHOICES = [(TYPE_MP4, "MP4 Progressive / Byte-Range"), (TYPE_HLS, "HLS Stream (.m3u8)")]

    LICENSE_ORIGINAL = "original"
    LICENSE_CC0 = "cc0"
    LICENSE_PUBLIC_DOMAIN = "public_domain"
    LICENSE_LICENSED = "licensed"
    LICENSE_CHOICES = [
        (LICENSE_ORIGINAL, "Original Procedural / Studio Production"),
        (LICENSE_CC0, "Creative Commons CC0"),
        (LICENSE_PUBLIC_DOMAIN, "Public Domain"),
        (LICENSE_LICENSED, "Commercial License"),
    ]

    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="media_assets")
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, null=True, blank=True, related_name="media_assets")
    asset_type = models.CharField(max_length=16, choices=TYPE_CHOICES, default=TYPE_MP4)
    storage_key = models.CharField(max_length=240, blank=True, default="")
    source_url = models.URLField(blank=True, default="")
    quality_label = models.CharField(max_length=24, default="1080p")
    duration_seconds = models.PositiveIntegerField(default=18)
    license_type = models.CharField(max_length=24, choices=LICENSE_CHOICES, default=LICENSE_ORIGINAL)
    license_notes = models.CharField(max_length=240, blank=True, default="Original procedural render for Aura Cinema")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if not self.storage_key and not self.source_url:
            raise ValidationError("Provide either a local storage key or a licensed external source URL.")

    def __str__(self) -> str:
        target = self.episode or self.title
        return f"{target} ({self.asset_type} - {self.quality_label})"


class SubtitleTrack(models.Model):
    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="subtitle_tracks")
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, null=True, blank=True, related_name="subtitle_tracks")
    language_code = models.CharField(max_length=16, default="en")
    label = models.CharField(max_length=40, default="English")
    file_key = models.CharField(max_length=240)
    is_default = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.title.title} [{self.label}]"


class AudioTrack(models.Model):
    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="audio_tracks")
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, null=True, blank=True, related_name="audio_tracks")
    language_code = models.CharField(max_length=16, default="en")
    label = models.CharField(max_length=40, default="English (Original)")
    channel_layout = models.CharField(max_length=24, default="Stereo AAC")

    def __str__(self) -> str:
        return f"{self.title.title} Audio [{self.label}]"
