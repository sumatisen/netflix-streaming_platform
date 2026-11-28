import math
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.db import transaction

from apps.catalog.models import Episode, MediaAsset, Title
from apps.profiles.models import ViewerProfile
from apps.subscriptions.models import Subscription

from .models import WatchHistory, WatchProgress

_signer = TimestampSigner(salt="aura-playback-stream")


def sign_media_token(asset_id: int, profile_id: int) -> str:
    """Issue a time-limited signed token tying a media asset to a viewer profile."""
    return _signer.sign(f"{asset_id}:{profile_id}")


def verify_media_token(token: str, expected_asset_id: int, expected_profile_id: int) -> bool:
    """Verify signed playback token signature, expiration TTL, and matching asset/profile."""
    try:
        raw = _signer.unsign(token, max_age=settings.PLAYBACK_URL_TTL_SECONDS)
        aid_str, pid_str = raw.split(":", 1)
        return int(aid_str) == expected_asset_id and int(pid_str) == expected_profile_id
    except (BadSignature, SignatureExpired, ValueError):
        return False


def check_playback_entitlement(user, profile: ViewerProfile, title: Title):
    """Verify publication state, availability window, maturity rating, and subscription entitlement."""
    if not title.is_currently_available:
        raise PermissionDenied("This title is not currently available for streaming.")
    if title.maturity_rank > profile.effective_max_maturity_rank():
        raise PermissionDenied("This title exceeds the active profile's maturity rating.")
    sub = Subscription.objects.filter(user=user).first()
    if sub and not sub.allows_streaming:
        raise PermissionDenied("Your subscription is inactive. Update billing to resume streaming.")


def select_media_asset(title: Title, episode: Episode | None = None) -> MediaAsset | None:
    if episode:
        ep_asset = MediaAsset.objects.filter(title=title, episode=episode, is_active=True).first()
        if ep_asset:
            return ep_asset
    return MediaAsset.objects.filter(title=title, episode__isnull=True, is_active=True).first() or MediaAsset.objects.filter(title=title, is_active=True).first()


@transaction.atomic
def record_watch_progress(
    profile: ViewerProfile,
    title: Title,
    position: float,
    duration: float,
    episode: Episode | None = None,
    client_ts: int = 0,
    explicit_completed: bool = False,
) -> WatchProgress:
    """Validate and persist progress while guarding against stale overwrites and invalid inputs."""
    if not math.isfinite(position) or not math.isfinite(duration):
        raise ValidationError("Non-finite timing values are not permitted.")
    if position < 0 or duration <= 0:
        raise ValidationError("Playback position must be non-negative and duration must be positive.")
    if position > duration + 10:
        raise ValidationError("Playback position cannot exceed media duration.")

    clamped_pos = min(position, duration)
    ratio = clamped_pos / duration
    is_completed = bool(explicit_completed or ratio >= settings.COMPLETION_THRESHOLD_RATIO)

    existing = WatchProgress.objects.filter(profile=profile, title=title, episode=episode).first()
    if existing and client_ts and existing.last_client_ts > client_ts:
        return existing

    entry, _ = WatchProgress.objects.update_or_create(
        profile=profile,
        title=title,
        episode=episode,
        defaults={
            "position_seconds": clamped_pos,
            "duration_seconds": duration,
            "completed": is_completed,
            "last_client_ts": client_ts or (existing.last_client_ts if existing else 0),
        },
    )
    WatchHistory.objects.update_or_create(profile=profile, title=title, episode=episode)
    return entry


def file_chunk_iterator(file_path: Path, offset: int, length: int, chunk_size: int = 65536):
    with open(file_path, "rb") as fh:
        fh.seek(offset)
        remaining = length
        while remaining > 0:
            chunk = fh.read(min(chunk_size, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk
