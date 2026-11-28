import secrets
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.core.security import rate_limit, safe_next_url
from apps.playback.models import WatchHistory, WatchProgress
from apps.subscriptions.models import Plan, Subscription

from .forms import AccountSettingsForm, LoginForm, RegistrationForm
from .services import (
    export_user_data_payload,
    login_or_create_google_user,
    register_user,
    send_verification_email,
    verify_email_token,
)

User = get_user_model()


@rate_limit("login", limit=12, window_seconds=60)
def login_view(request):
    if request.user.is_authenticated:
        return redirect("catalog:browse")

    form = LoginForm(request.POST or None, initial={"identifier": request.GET.get("email", "")})
    if request.method == "POST" and form.is_valid():
        identifier = form.cleaned_data["identifier"]
        password = form.cleaned_data["password"]
        remember_me = form.cleaned_data.get("remember_me", True)

        matched = (
            User.objects.filter(Q(email__iexact=identifier) | Q(username__iexact=identifier))
            .order_by("id")
            .first()
        )
        uname = matched.username if matched else identifier
        user = authenticate(request, username=uname, password=password)
        if user is not None and user.is_active:
            login(request, user)
            if not remember_me:
                request.session.set_expiry(0)
            messages.success(request, f"Welcome back, {user.first_name or user.username}.")
            return redirect(safe_next_url(request, reverse("profiles:select")))

        form.add_error(None, "Invalid credentials. Please check your email/username and password.")

    return render(request, "accounts/login.html", {"form": form, "is_auth_page": True})


@rate_limit("register", limit=8, window_seconds=60)
def register_view(request):
    if request.user.is_authenticated:
        return redirect("catalog:browse")

    initial = {
        "email": request.GET.get("email", ""),
        "plan_slug": request.GET.get("plan", "standard"),
    }
    form = RegistrationForm(request.POST or None, initial=initial)
    plans = Plan.objects.filter(is_active=True).order_by("price_cents")

    if request.method == "POST" and form.is_valid():
        user = register_user(
            full_name=form.cleaned_data["full_name"],
            username=form.cleaned_data["username"],
            email=form.cleaned_data["email"],
            password=form.cleaned_data["password"],
            plan_slug=form.cleaned_data.get("plan_slug") or "standard",
        )
        send_verification_email(request, user)
        login(request, user)
        messages.success(
            request,
            "Account created. In local dev, the verification link was written to the server console log.",
        )
        return redirect("profiles:select")

    return render(request, "accounts/register.html", {"form": form, "plans": plans, "is_auth_page": True})


def verify_email_view(request, uidb64: str, token: str):
    user = verify_email_token(uidb64, token)
    if user:
        messages.success(request, "Your email address has been verified.")
    else:
        messages.error(request, "That verification link is invalid or has expired.")
    return redirect("catalog:browse" if request.user.is_authenticated else "accounts:login")


@require_POST
def logout_view(request):
    logout(request)
    request.session.flush()
    messages.info(request, "You have been signed out cleanly.")
    return redirect("catalog:landing")


@login_required
def account_settings_view(request):
    form = AccountSettingsForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Account preferences updated.")
        return redirect("accounts:settings")

    subscription = Subscription.objects.select_related("plan").filter(user=request.user).first()
    profiles = request.user.profiles.all()
    history_items = (
        WatchHistory.objects.select_related("title", "episode", "profile")
        .filter(profile__user=request.user)
        .order_by("-watched_at")[:8]
    )

    return render(
        request,
        "accounts/settings.html",
        {
            "form": form,
            "subscription": subscription,
            "profiles": profiles,
            "history_items": history_items,
        },
    )


@login_required
@require_POST
def clear_watch_history_view(request):
    WatchProgress.objects.filter(profile__user=request.user).delete()
    WatchHistory.objects.filter(profile__user=request.user).delete()
    messages.info(request, "All watch history and resume positions for your account were cleared.")
    return redirect("accounts:settings")


@login_required
def export_data_view(request):
    payload = export_user_data_payload(request.user)
    resp = JsonResponse(payload, json_dumps_params={"indent": 2, "default": str})
    resp["Content-Disposition"] = 'attachment; filename="aura-cinema-account-export.json"'
    return resp


@login_required
@require_POST
def delete_account_view(request):
    confirm_text = request.POST.get("confirm_delete", "").strip().upper()
    if confirm_text != "DELETE":
        messages.error(request, 'Type "DELETE" to confirm permanent account removal.')
        return redirect("accounts:settings")

    user = request.user
    logout(request)
    user.delete()
    request.session.flush()
    messages.info(request, "Your account and all associated profile data have been permanently deleted.")
    return redirect("catalog:landing")


def google_oauth_login(request):
    client_id = getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "")
    client_secret = getattr(settings, "GOOGLE_OAUTH_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        if getattr(settings, "ALLOW_GOOGLE_SANDBOX", False):
            return redirect("accounts:google_sandbox")
        messages.error(request, "Google sign-in is not configured in this environment.")
        return redirect("accounts:login")

    state = secrets.token_urlsafe(24)
    request.session["google_oauth_state"] = state
    redirect_uri = getattr(settings, "GOOGLE_OAUTH_REDIRECT_URI", "") or request.build_absolute_uri(
        reverse("accounts:google_callback")
    )
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "online",
        "prompt": "select_account",
        "state": state,
    }
    return redirect(f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}")


def google_oauth_callback(request):
    if request.GET.get("error"):
        messages.error(request, "Google sign-in was canceled.")
        return redirect("accounts:login")

    state = request.GET.get("state", "")
    expected = request.session.pop("google_oauth_state", None)
    if not expected or not secrets.compare_digest(state, expected):
        messages.error(request, "Invalid OAuth state parameter. Please try again.")
        return redirect("accounts:login")

    code = request.GET.get("code", "")
    if not code:
        messages.error(request, "Missing authorization code from Google.")
        return redirect("accounts:login")

    redirect_uri = getattr(settings, "GOOGLE_OAUTH_REDIRECT_URI", "") or request.build_absolute_uri(
        reverse("accounts:google_callback")
    )
    try:
        token_resp = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
                "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=10,
        )
        token_resp.raise_for_status()
        access_token = token_resp.json().get("access_token")
        if not access_token:
            raise ValueError("Missing access_token")

        userinfo_resp = requests.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        userinfo_resp.raise_for_status()
        info = userinfo_resp.json()
    except Exception:
        messages.error(request, "Could not verify Google authentication token.")
        return redirect("accounts:login")

    email = info.get("email")
    sub = info.get("sub")
    if not email or not sub:
        messages.error(request, "Google account did not supply an email address.")
        return redirect("accounts:login")

    user = login_or_create_google_user(
        request,
        sub=sub,
        email=email,
        full_name=info.get("name", ""),
        avatar_url=info.get("picture", ""),
    )
    messages.success(request, f"Signed in via Google as {user.email}.")
    return redirect("profiles:select")


def google_oauth_sandbox(request):
    if not getattr(settings, "ALLOW_GOOGLE_SANDBOX", False):
        raise Http404("Google sandbox is disabled in production.")
    if request.user.is_authenticated:
        return redirect("catalog:browse")

    errors = {}
    if request.method == "POST":
        preset = request.POST.get("preset", "")
        if preset == "elena":
            login_or_create_google_user(request, "sandbox-google-1", "poorak.pandey@gmail.com", "Poorak Pandey")
            messages.success(request, "Signed in with Google (poorak.pandey@gmail.com).")
            return redirect("profiles:select")
        if preset == "arjun":
            login_or_create_google_user(request, "sandbox-google-2", "gunj.tibrewala@gmail.com", "Gunj Tibrewala")
            messages.success(request, "Signed in with Google (gunj.tibrewala@gmail.com).")
            return redirect("profiles:select")

        custom_email = request.POST.get("email", "").strip()
        custom_name = request.POST.get("full_name", "").strip() or "Sandbox Viewer"
        try:
            validate_email(custom_email)
        except ValidationError:
            errors["email"] = "Enter a valid email address."
        else:
            login_or_create_google_user(request, f"sandbox-{custom_email.lower()}", custom_email, custom_name)
            messages.success(request, f"Signed in with Development Google Sandbox ({custom_email}).")
            return redirect("profiles:select")

    return render(
        request,
        "accounts/google_sandbox.html",
        {
            "errors": errors,
            "callback_uri": request.build_absolute_uri(reverse("accounts:google_callback")),
            "is_auth_page": True,
        },
    )
