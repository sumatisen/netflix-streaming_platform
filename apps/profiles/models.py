from django.conf import settings
from django.db import models

MATURITY_RANKS = {
    "TV-Y": 5,
    "G": 10,
    "TV-G": 10,
    "TV-Y7": 15,
    "PG": 20,
    "TV-PG": 20,
    "PG-13": 40,
    "TV-14": 50,
    "R": 80,
    "TV-MA": 90,
}


class ViewerProfile(models.Model):
    """Viewer profile scoped to an account with maturity, subtitle, audio, and motion settings."""

    AVATAR_SAPPHIRE = "sapphire"
    AVATAR_TITANIUM = "titanium"
    AVATAR_AMBER = "amber"
    AVATAR_EMERALD = "emerald"
    AVATAR_AURORA_KIDS = "aurora-kids"
    AVATAR_CHOICES = [
        (AVATAR_SAPPHIRE, "Glacier Sapphire"),
        (AVATAR_TITANIUM, "Space Titanium"),
        (AVATAR_AMBER, "Champagne Gold"),
        (AVATAR_EMERALD, "Deep Pine"),
        (AVATAR_AURORA_KIDS, "Aurora Kids"),
    ]

    MATURITY_CHOICES = [
        ("G", "All Ages (G)"),
        ("PG", "Kids & Family (PG)"),
        ("PG-13", "Teens (PG-13)"),
        ("TV-14", "Young Adults (TV-14)"),
        ("TV-MA", "All Maturity Levels (TV-MA)"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profiles",
    )
    name = models.CharField(max_length=40)
    avatar_key = models.CharField(max_length=24, choices=AVATAR_CHOICES, default=AVATAR_SAPPHIRE)
    preferred_language = models.CharField(max_length=16, default="en")
    maturity_level = models.CharField(max_length=16, choices=MATURITY_CHOICES, default="TV-MA")
    is_kids = models.BooleanField(default=False)
    autoplay_next = models.BooleanField(default=True)
    autoplay_previews = models.BooleanField(default=True)
    preferred_subtitles = models.CharField(max_length=16, default="en")
    preferred_audio = models.CharField(max_length=16, default="en")
    reduce_motion = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["user", "created_at"])]

    def save(self, *args, **kwargs):
        if self.is_kids and MATURITY_RANKS.get(self.maturity_level, 999) > 20:
            self.maturity_level = "PG"
        super().save(*args, **kwargs)

    def effective_max_maturity_rank(self) -> int:
        rank = MATURITY_RANKS.get(self.maturity_level, 20)
        if self.is_kids:
            return min(rank, 20)
        return rank

    def __str__(self) -> str:
        return f"{self.user.email}: {self.name}"
