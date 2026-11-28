from django.conf import settings


def platform_context(request):
    """Provide active profile (ownership-verified), theme, reduced-motion, and environment flags."""
    active_profile = None
    user_profiles = []

    if request.user.is_authenticated:
        from apps.profiles.models import ViewerProfile

        user_profiles = list(ViewerProfile.objects.filter(user=request.user).order_by("created_at", "id"))
        if not user_profiles:
            active_profile = ViewerProfile.objects.create(
                user=request.user,
                name=(request.user.first_name or request.user.email.split("@")[0] or "Viewer")[:40],
                avatar_key=ViewerProfile.AVATAR_SAPPHIRE,
            )
            user_profiles = [active_profile]
        else:
            sess_pid = request.session.get("active_profile_id")
            active_profile = next((p for p in user_profiles if p.id == sess_pid), None)
            if not active_profile:
                active_profile = user_profiles[0]
                request.session["active_profile_id"] = active_profile.id

    ui_theme = request.session.get("ui_theme", "dark")
    if ui_theme not in {"dark", "light"}:
        ui_theme = "dark"

    google_oauth_live = bool(
        getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "")
        and getattr(settings, "GOOGLE_OAUTH_CLIENT_SECRET", "")
    )

    return {
        "brand_name": "NETFLIX",
        "active_profile": active_profile,
        "user_profiles": user_profiles,
        "ui_theme": ui_theme,
        "reduce_motion": bool(active_profile and active_profile.reduce_motion),
        "google_oauth_live": google_oauth_live,
        "allow_google_sandbox": getattr(settings, "ALLOW_GOOGLE_SANDBOX", False),
        "billing_sandbox_enabled": getattr(settings, "BILLING_SANDBOX_ENABLED", False),
    }
