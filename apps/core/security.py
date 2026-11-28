from functools import wraps

from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.utils.http import url_has_allowed_host_and_scheme


def safe_next_url(request, fallback: str) -> str:
    """Validate next/redirect URL against allowed hosts."""
    target = request.POST.get("next") or request.GET.get("next") or ""
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return fallback


def is_ajax_request(request) -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


def client_ip(request) -> str:
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "127.0.0.1")


def rate_limit(key_prefix: str, limit: int = 10, window_seconds: int = 60):
    """Simple cache-backed rate limiter for authentication & sensitive endpoints."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if request.method == "POST":
                key = f"rl:{key_prefix}:{client_ip(request)}"
                count = cache.get(key, 0)
                if count >= limit:
                    if is_ajax_request(request):
                        return JsonResponse(
                            {"ok": False, "error": "Too many requests. Please wait a moment and try again."},
                            status=429,
                        )
                    return HttpResponse(
                        "Too many attempts. Please wait a minute and try again.",
                        status=429,
                        content_type="text/plain",
                    )
                cache.set(key, count + 1, timeout=window_seconds)
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
