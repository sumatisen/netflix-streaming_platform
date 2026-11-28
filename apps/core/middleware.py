import uuid

from .logging_filters import set_current_request_id


class RequestContextAndSecurityMiddleware:
    """Attach request IDs for log correlation and enforce baseline security headers."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        request.request_id = req_id
        set_current_request_id(req_id)

        response = self.get_response(request)
        response["X-Request-ID"] = req_id
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        response.setdefault(
            "Content-Security-Policy",
            (
                "default-src 'self'; "
                "script-src 'self'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "media-src 'self' blob: https:; "
                "font-src 'self' data:; "
                "connect-src 'self'; "
                "frame-ancestors 'none'; "
                "base-uri 'self'; "
                "form-action 'self' https://accounts.google.com;"
            ),
        )
        return response
