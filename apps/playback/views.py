import json
import mimetypes
import re
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.catalog.models import Episode, MediaAsset, SubtitleTrack
from apps.catalog.selectors import get_accessible_title_or_raise
from apps.profiles.services import get_active_profile

from .models import WatchHistory, WatchProgress
from .services import (
    check_playback_entitlement,
    file_chunk_iterator,
    record_watch_progress,
    select_media_asset,
    sign_media_token,
    verify_media_token,
)


def player_view(request, slug: str):
    """Initialize video player with signed stream URL, tracks, resume state, and next episode."""
    profile = get_active_profile(request)
    title = get_accessible_title_or_raise(profile, slug)
    if profile is not None:
        check_playback_entitlement(request.user, profile, title)

    episodes = list(title.episodes.select_related("season").filter(is_published=True).order_by("season__season_number", "episode_number"))
    current_episode = None
    next_episode = None
    ep_id = request.GET.get("episode")

    if title.kind == title.KIND_SERIES and episodes:
        if ep_id and ep_id.isdigit():
            current_episode = next((e for e in episodes if e.id == int(ep_id)), None)
        if not current_episode:
            current_episode = episodes[0]
        idx = episodes.index(current_episode)
        if idx + 1 < len(episodes):
            next_episode = episodes[idx + 1]

    asset = select_media_asset(title, current_episode)
    signed_stream_url = ""
    if asset:
        if asset.source_url:
            signed_stream_url = asset.source_url
        elif asset.storage_key:
            pid = profile.id if profile else 0
            token = sign_media_token(asset.id, pid)
            signed_stream_url = f"{reverse('playback:stream', kwargs={'asset_id': asset.id})}?token={token}"

    subtitles = list(SubtitleTrack.objects.filter(title=title, episode=current_episode))
    if not subtitles:
        subtitles = list(SubtitleTrack.objects.filter(title=title, episode__isnull=True))

    audio_tracks = list(title.audio_tracks.all())

    progress = WatchProgress.objects.filter(profile=profile, title=title, episode=current_episode).first() if profile else None
    resume_seconds = 0.0
    if progress and not progress.completed and request.GET.get("restart") != "1":
        resume_seconds = progress.position_seconds

    return render(
        request,
        "playback/player.html",
        {
            "title": title,
            "current_episode": current_episode,
            "next_episode": next_episode,
            "episodes": episodes,
            "asset": asset,
            "stream_url": signed_stream_url,
            "subtitles": subtitles,
            "audio_tracks": audio_tracks,
            "resume_seconds": resume_seconds,
            "autoplay_next": profile.autoplay_next if profile else True,
        },
    )


def stream_media_view(request, asset_id: int):
    """Serve media via HTTP 206 byte-range only after verifying signed URL + profile authorization."""
    profile = get_active_profile(request)
    asset = get_object_or_404(MediaAsset.objects.select_related("title"), id=asset_id, is_active=True)

    pid = profile.id if profile else 0
    token = request.GET.get("token", "")
    if not verify_media_token(token, asset.id, pid):
        raise PermissionDenied("Invalid or expired playback authorization token.")

    if profile is not None:
        check_playback_entitlement(request.user, profile, asset.title)

    file_path = Path(settings.MEDIA_ROOT) / asset.storage_key
    if not asset.storage_key or not file_path.exists():
        raise Http404("Media file unavailable.")

    file_size = file_path.stat().st_size
    content_type, _ = mimetypes.guess_type(str(file_path))
    content_type = content_type or "video/mp4"

    range_header = request.META.get("HTTP_RANGE", "").strip()
    match = re.match(r"bytes=(\d+)-(\d*)", range_header)
    if match:
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else file_size - 1
        end = min(end, file_size - 1)
        if start >= file_size or start > end:
            resp = HttpResponse(status=416)
            resp["Content-Range"] = f"bytes */{file_size}"
            return resp
        length = end - start + 1
        resp = StreamingHttpResponse(file_chunk_iterator(file_path, start, length), status=206, content_type=content_type)
        resp["Content-Length"] = str(length)
        resp["Content-Range"] = f"bytes {start}-{end}/{file_size}"
        resp["Accept-Ranges"] = "bytes"
        return resp

    resp = FileResponse(open(file_path, "rb"), content_type=content_type)
    resp["Content-Length"] = str(file_size)
    resp["Accept-Ranges"] = "bytes"
    return resp


def stream_subtitle_view(request, track_id: int):
    profile = get_active_profile(request)
    track = get_object_or_404(SubtitleTrack.objects.select_related("title"), id=track_id)
    if profile is not None:
        check_playback_entitlement(request.user, profile, track.title)
    vtt_path = Path(settings.MEDIA_ROOT) / track.file_key
    if not vtt_path.exists():
        raise Http404("Subtitle track missing.")
    return HttpResponse(vtt_path.read_text(encoding="utf-8"), content_type="text/vtt; charset=utf-8")


@login_required
@require_POST
def save_progress_view(request, slug: str):
    profile = get_active_profile(request)
    title = get_accessible_title_or_raise(profile, slug)
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "Invalid JSON body"}, status=400)

    try:
        pos = float(payload.get("position", 0))
        dur = float(payload.get("duration", 18))
        client_ts = int(payload.get("client_ts", 0))
    except (TypeError, ValueError):
        return JsonResponse({"ok": False, "error": "Numeric position and duration required."}, status=400)

    ep_id = payload.get("episode_id")
    episode = Episode.objects.filter(id=int(ep_id), series=title).first() if str(ep_id or "").isdigit() else None

    try:
        entry = record_watch_progress(
            profile=profile,
            title=title,
            position=pos,
            duration=dur,
            episode=episode,
            client_ts=client_ts,
            explicit_completed=bool(payload.get("completed", False)),
        )
    except ValidationError as exc:
        return JsonResponse({"ok": False, "error": str(exc.message)}, status=400)

    return JsonResponse({"ok": True, "percent": entry.percent_watched, "completed": entry.completed})


@login_required
def history_list_view(request):
    profile = get_active_profile(request)
    entries = WatchHistory.objects.select_related("title", "episode").filter(profile=profile).order_by("-watched_at")
    return render(request, "playback/history.html", {"entries": entries})


@login_required
@require_POST
def delete_history_item_view(request, history_id: int):
    profile = get_active_profile(request)
    item = get_object_or_404(WatchHistory, id=history_id, profile=profile)
    WatchProgress.objects.filter(profile=profile, title=item.title, episode=item.episode).delete()
    item.delete()
    messages.info(request, "Removed item from profile watch history.")
    return redirect("playback:history")
