from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ProfileForm
from .models import ViewerProfile


@login_required
def select_profile_view(request):
    profiles = list(ViewerProfile.objects.filter(user=request.user))
    if not profiles:
        profiles = [
            ViewerProfile.objects.create(
                user=request.user,
                name=(request.user.first_name or request.user.username)[:40],
            )
        ]

    form = ProfileForm()
    return render(
        request,
        "profiles/select.html",
        {
            "profiles": profiles,
            "form": form,
            "manage_mode": request.GET.get("manage") == "1",
            "max_profiles": settings.MAX_PROFILES_PER_ACCOUNT,
        },
    )


@login_required
@require_POST
def create_profile_view(request):
    count = ViewerProfile.objects.filter(user=request.user).count()
    if count >= settings.MAX_PROFILES_PER_ACCOUNT:
        messages.error(request, f"Accounts may have at most {settings.MAX_PROFILES_PER_ACCOUNT} profiles.")
        return redirect("profiles:select")

    form = ProfileForm(request.POST)
    if form.is_valid():
        prof = form.save(commit=False)
        prof.user = request.user
        prof.save()
        request.session["active_profile_id"] = prof.id
        messages.success(request, f'Created profile "{prof.name}".')
    else:
        messages.error(request, "Please check profile details and try again.")
    return redirect("profiles:select")


@login_required
def edit_profile_view(request, profile_id: int):
    profile = get_object_or_404(ViewerProfile, id=profile_id, user=request.user)
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f'Updated preferences for "{profile.name}".')
        return redirect("profiles:select")
    return render(request, "profiles/edit.html", {"profile": profile, "form": form})


@login_required
@require_POST
def delete_profile_view(request, profile_id: int):
    profiles = list(ViewerProfile.objects.filter(user=request.user))
    target = get_object_or_404(ViewerProfile, id=profile_id, user=request.user)
    if len(profiles) <= 1:
        messages.error(request, "At least one profile is required on an account.")
        return redirect("profiles:select")
    target.delete()
    if request.session.get("active_profile_id") == profile_id:
        request.session.pop("active_profile_id", None)
    messages.info(request, f'Profile "{target.name}" removed.')
    return redirect("profiles:select")


@login_required
def switch_profile_view(request, profile_id: int):
    profile = get_object_or_404(ViewerProfile, id=profile_id, user=request.user)
    request.session["active_profile_id"] = profile.id
    return redirect("catalog:browse")
