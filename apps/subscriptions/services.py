import hashlib
import hmac
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import PaymentEvent, Plan, Subscription


def verify_webhook_signature(raw_body: bytes, signature_header: str) -> bool:
    """Verify HMAC-SHA256 signature sent in X-Aura-Signature."""
    secret = getattr(settings, "BILLING_WEBHOOK_SECRET", "").encode("utf-8")
    if not secret or not signature_header:
        return False
    expected = hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
    provided = signature_header.replace("sha256=", "").strip()
    return hmac.compare_digest(expected, provided)


@transaction.atomic
def apply_sandbox_subscription(user, plan: Plan) -> Subscription:
    """Development-only sandbox subscription transition (no real payment processed)."""
    sub, _ = Subscription.objects.update_or_create(
        user=user,
        defaults={
            "plan": plan,
            "status": Subscription.STATUS_FREE if plan.price_cents == 0 else Subscription.STATUS_ACTIVE,
            "provider": "sandbox",
            "provider_subscription_id": f"sbx_sub_{user.id}_{plan.slug}",
            "current_period_end": timezone.now() + timedelta(days=30),
        },
    )
    return sub


@transaction.atomic
def process_webhook_event(event_id: str, event_type: str, payload: dict) -> tuple[bool, str]:
    """Process a signed payment webhook idempotently."""
    if not event_id or not event_type:
        return False, "Missing event_id or event_type"

    try:
        event, created = PaymentEvent.objects.get_or_create(
            provider_event_id=event_id,
            defaults={
                "event_type": event_type,
                "payload_summary": payload,
                "signature_valid": True,
            },
        )
    except IntegrityError:
        return True, "Duplicate event ignored"

    if not created:
        return True, "Duplicate event ignored"

    sub_id = payload.get("provider_subscription_id", "")
    sub = Subscription.objects.filter(provider_subscription_id=sub_id).first()
    if not sub and payload.get("user_id"):
        sub = Subscription.objects.filter(user_id=payload.get("user_id")).first()

    if sub:
        event.subscription = sub
        event.save(update_fields=["subscription"])
        status_map = {
            "invoice.paid": Subscription.STATUS_ACTIVE,
            "invoice.payment_failed": Subscription.STATUS_PAST_DUE,
            "subscription.canceled": Subscription.STATUS_CANCELED,
            "subscription.expired": Subscription.STATUS_EXPIRED,
        }
        if event_type in status_map:
            sub.status = status_map[event_type]
            sub.save(update_fields=["status", "updated_at"])

    return True, "Processed"
