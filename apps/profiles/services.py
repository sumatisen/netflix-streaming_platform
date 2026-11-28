from .models import ViewerProfile


def get_active_profile(request):
    """Resolve and verify ownership of the active profile for the logged-in user."""
    if not request.user.is_authenticated:
        return None
    profile_id = request.session.get("active_profile_id")
    if profile_id:
        profile = ViewerProfile.objects.filter(id=profile_id, user=request.user).first()
        if profile:
            return profile
    profile = ViewerProfile.objects.filter(user=request.user).order_by("created_at", "id").first()
    if not profile:
        profile = ViewerProfile.objects.create(
            user=request.user,
            name=(request.user.first_name or request.user.username or "Viewer")[:40],
        )
    request.session["active_profile_id"] = profile.id
    return profile
