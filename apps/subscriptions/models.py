from django.conf import settings
from django.db import models


class Plan(models.Model):
    """Configurable subscription plan with stream & resolution entitlements."""

    INTERVAL_MONTH = "month"
    INTERVAL_YEAR = "year"
    INTERVAL_CHOICES = [(INTERVAL_MONTH, "Monthly"), (INTERVAL_YEAR, "Annual")]

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=60)
    description = models.TextField()
    price_cents = models.PositiveIntegerField(default=0)
    currency = models.CharField(max_length=8, default="USD")
    billing_interval = models.CharField(max_length=16, choices=INTERVAL_CHOICES, default=INTERVAL_MONTH)
    max_streams = models.PositiveIntegerField(default=2)
    max_resolution = models.CharField(max_length=40, default="1080p HD")
    badge = models.CharField(max_length=40, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["price_cents", "name"]

    @property
    def display_price(self) -> str:
        if self.price_cents == 0:
            return "Free"
        dollars = self.price_cents / 100
        return f"${dollars:.2f}/{self.billing_interval}"

    def __str__(self) -> str:
        return f"{self.name} ({self.display_price})"


class Subscription(models.Model):
    """Tracks account subscription lifecycle without storing raw card data."""

    STATUS_FREE = "free"
    STATUS_TRIAL = "trial"
    STATUS_ACTIVE = "active"
    STATUS_PAST_DUE = "past_due"
    STATUS_CANCELED = "canceled"
    STATUS_EXPIRED = "expired"
    STATUS_PENDING = "payment_pending"

    STATUS_CHOICES = [
        (STATUS_FREE, "Free Tier"),
        (STATUS_TRIAL, "Trial"),
        (STATUS_ACTIVE, "Active"),
        (STATUS_PAST_DUE, "Past Due"),
        (STATUS_CANCELED, "Canceled"),
        (STATUS_EXPIRED, "Expired"),
        (STATUS_PENDING, "Payment Pending"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscription",
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_TRIAL)
    provider = models.CharField(max_length=32, default="sandbox")
    provider_customer_id = models.CharField(max_length=120, blank=True, default="")
    provider_subscription_id = models.CharField(max_length=120, blank=True, default="")
    current_period_end = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def allows_streaming(self) -> bool:
        return self.status in {self.STATUS_FREE, self.STATUS_TRIAL, self.STATUS_ACTIVE}

    def __str__(self) -> str:
        return f"{self.user.email} -> {self.plan.name} [{self.status}]"


class PaymentEvent(models.Model):
    """Idempotent audit record of payment provider webhook events."""

    provider_event_id = models.CharField(max_length=120, unique=True)
    event_type = models.CharField(max_length=80)
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payment_events",
    )
    payload_summary = models.JSONField(default=dict)
    signature_valid = models.BooleanField(default=False)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-processed_at"]

    def __str__(self) -> str:
        return f"{self.event_type} ({self.provider_event_id})"
