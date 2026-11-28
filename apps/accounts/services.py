import re
from django.conf import settings
from django.contrib.auth import get_user_model, login
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from apps.profiles.models import ViewerProfile
from apps.subscriptions.models import Plan, Subscription

User = get_user_model()


def _unique_username(seed: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "", seed.lower()) or "viewer"
    candidate = cleaned[:24]
    idx = 1
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f"{cleaned[:18]}_{idx}"
        idx += 1
    return candidate


@transaction.atomic
def register_user(full_name: str, username: str, email: str, password: str, plan_slug: str = "standard"):
    parts = full_name.strip().split(maxsplit=1)
    first_name = parts[0] if parts else ""
    last_name = parts[1] if len(parts) > 1 else ""

    user = User.objects.create_user(
        username=username,
        email=email.strip().lower(),
        password=password,
        first_name=first_name,
        last_name=last_name,
        email_verified=False,
    )
    ViewerProfile.objects.create(
        user=user,
        name=(first_name or username)[:40],
        avatar_key=ViewerProfile.AVATAR_SAPPHIRE,
    )
    plan = Plan.objects.filter(slug=plan_slug, is_active=True).first() or Plan.objects.filter(is_active=True).first()
    if plan:
        Subscription.objects.create(
            user=user,
            plan=plan,
            status=Subscription.STATUS_TRIAL if plan.price_cents > 0 else Subscription.STATUS_FREE,
            provider="sandbox",
        )
    return user


def send_verification_email(request, user) -> str:
    """Send verification link via Django's configured email backend (console in local dev)."""
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    verify_url = request.build_absolute_uri(
        reverse("accounts:verify_email", kwargs={"uidb64": uidb64, "token": token})
    )
    send_mail(
        subject="Verify your Aura Cinema email address",
        message=f"Welcome to Aura Cinema!\n\nVerify your email by opening this link:\n{verify_url}\n",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return verify_url


def verify_email_token(uidb64: str, token: str):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except Exception:
        return None
    if default_token_generator.check_token(user, token):
        user.email_verified = True
        user.save(update_fields=["email_verified"])
        return user
    return None


@transaction.atomic
def login_or_create_google_user(request, sub: str, email: str, full_name: str, avatar_url: str = ""):
    norm_email = email.strip().lower()
    user = User.objects.filter(google_sub=sub).first() or User.objects.filter(email__iexact=norm_email).first()

    if not user:
        parts = full_name.strip().split(maxsplit=1)
        user = User.objects.create_user(
            username=_unique_username(norm_email.split("@")[0]),
            email=norm_email,
            password=None,
            first_name=(parts[0] if parts else norm_email.split("@")[0])[:30],
            last_name=(parts[1] if len(parts) > 1 else "")[:150],
            email_verified=True,
            auth_provider=User.PROVIDER_GOOGLE,
            google_sub=sub,
            avatar_url=avatar_url,
        )
        user.set_unusable_password()
        user.save()
    else:
        changed = []
        if not user.google_sub:
            user.google_sub = sub
            changed.append("google_sub")
        if avatar_url and user.avatar_url != avatar_url:
            user.avatar_url = avatar_url
            changed.append("avatar_url")
        if not user.email_verified:
            user.email_verified = True
            changed.append("email_verified")
        if changed:
            user.save(update_fields=changed)

    if not ViewerProfile.objects.filter(user=user).exists():
        ViewerProfile.objects.create(
            user=user,
            name=(user.first_name or user.username)[:40],
            avatar_key=ViewerProfile.AVATAR_SAPPHIRE,
        )
    if not hasattr(user, "subscription"):
        plan = Plan.objects.filter(is_active=True).first()
        if plan:
            Subscription.objects.create(user=user, plan=plan, status=Subscription.STATUS_ACTIVE, provider="google_oauth")

    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return user


def export_user_data_payload(user) -> dict:
    """Export user account, profiles, watchlist, and progress for privacy compliance."""
    from apps.playback.models import WatchProgress
    from apps.watchlist.models import WatchlistItem

    profiles = list(user.profiles.values("id", "name", "maturity_level", "is_kids", "preferred_language", "created_at"))
    watchlist = list(
        WatchlistItem.objects.filter(profile__user=user).values("profile__name", "title__title", "added_at")
    )
    progress = list(
        WatchProgress.objects.filter(profile__user=user).values(
            "profile__name", "title__title", "position_seconds", "completed", "updated_at"
        )
    )
    return {
        "account": {
            "email": user.email,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email_verified": user.email_verified,
            "auth_provider": user.auth_provider,
            "date_joined": user.date_joined.isoformat(),
        },
        "profiles": profiles,
        "watchlist": watchlist,
        "watch_progress": progress,
    }
