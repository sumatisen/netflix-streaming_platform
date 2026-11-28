from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model with normalized unique email and external auth metadata."""

    PROVIDER_PASSWORD = "password"
    PROVIDER_GOOGLE = "google"

    email = models.EmailField(unique=True)
    email_verified = models.BooleanField(default=False)
    auth_provider = models.CharField(max_length=24, default=PROVIDER_PASSWORD)
    google_sub = models.CharField(max_length=128, null=True, blank=True, unique=True)
    avatar_url = models.URLField(blank=True, default="")
    marketing_opt_in = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.email or self.username
