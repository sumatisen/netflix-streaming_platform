import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Plan, Subscription
from .services import apply_sandbox_subscription, process_webhook_event, verify_webhook_signature


def plans_overview_view(request):
    plans = Plan.objects.filter(is_active=True).order_by("price_cents")
    current_sub = None
    if request.user.is_authenticated:
        current_sub = Subscription.objects.select_related("plan").filter(user=request.user).first()
    return render(
        request,
        "subscriptions/plans.html",
        {"plans": plans, "current_sub": current_sub},
    )


@login_required
def checkout_view(request, slug: str):
    plan = get_object_or_404(Plan, slug=slug, is_active=True)
    if request.method == "POST":
        if not getattr(settings, "BILLING_SANDBOX_ENABLED", False):
            messages.error(
                request,
                "Hosted billing provider credentials are required in production. Sandbox checkout is disabled.",
            )
            return redirect("subscriptions:plans")

        apply_sandbox_subscription(request.user, plan)
        messages.success(
            request,
            f"Development Sandbox: Activated {plan.name} plan. No real payment was charged.",
        )
        return redirect("accounts:settings")

    return render(request, "subscriptions/checkout.html", {"plan": plan})


@login_required
@require_POST
def cancel_subscription_view(request):
    sub = Subscription.objects.filter(user=request.user).first()
    if sub:
        sub.status = Subscription.STATUS_CANCELED
        sub.save(update_fields=["status", "updated_at"])
        messages.info(request, "Your subscription has been canceled.")
    return redirect("accounts:settings")


@csrf_exempt
@require_POST
def webhook_view(request):
    """Receive and idempotently process signed payment webhook events."""
    signature = request.headers.get("X-Aura-Signature", "")
    if not verify_webhook_signature(request.body, signature):
        return HttpResponseForbidden("Invalid webhook signature")

    try:
        data = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "Invalid JSON payload"}, status=400)

    ok, msg = process_webhook_event(
        event_id=str(data.get("event_id", "")),
        event_type=str(data.get("event_type", "")),
        payload=data,
    )
    status = 200 if ok else 400
    return JsonResponse({"ok": ok, "detail": msg}, status=status)
