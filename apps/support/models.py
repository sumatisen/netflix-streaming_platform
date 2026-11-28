from django.conf import settings
from django.db import models


class SupportInquiry(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="support_inquiries",
    )
    name = models.CharField(max_length=100)
    email = models.EmailField()
    topic = models.CharField(max_length=80)
    message = models.TextField()
    status = models.CharField(max_length=24, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Support inquiries"

    def __str__(self) -> str:
        return f"{self.email} - {self.topic}"
