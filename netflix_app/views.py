from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .models import ContactInquiry, MediaTitle, WatchlistItem

User = get_user_model()

STREAMING_PLANS = [
    {
        "slug": "basic",
        "name": "Basic with Ads",
        "price": "$6.99/mo",
        "resolution": "1080p Full HD",
        "screens": "2 supported devices at a time",
        "downloads": "2 devices",
        "badge": "Best Value",
        "features": [
            "Unlimited movies, series, and documentaries",
            "Watch on TV, laptop, tablet, and mobile",
            "Ad-supported streaming with brief breaks",
        ],
    },
    {
        "slug": "standard",
        "name": "Standard",
        "price": "$15.49/mo",
        "resolution": "1080p Full HD",
        "screens": "2 supported devices at a time",
        "downloads": "2 devices",
        "badge": "Most Popular",
        "features": [
            "Ad-free unlimited streaming across all genres",
            "Download titles for offline travel viewing",
            "Add up to 5 personalized viewer profiles",
        ],
    },
    {
        "slug": "premium",
        "name": "Premium 4K",
        "price": "$22.99/mo",
        "resolution": "4K Ultra HD + HDR",
        "screens": "4 supported devices at a time",
        "downloads": "6 devices",
        "badge": "Cinema Grade",
        "features": [
            "Crisp 4K Ultra HD and Spatial Audio support",
            "Stream on 4 screens simultaneously",
            "Priority access to Netflix Originals premieres",
        ],
    },
]

JOIN_REASONS = [
    {
        "title": "Enjoy on your TV",
        "description": "Stream on Smart TVs, consoles, streaming sticks, and desktop browsers with instant resume.",
        "icon": "tv",
    },
    {
        "title": "Download to watch offline",
        "description": "Save your favorite series and films in one tap so they are ready on flights and commutes.",
        "icon": "download",
    },
    {
        "title": "Watch everywhere",
        "description": "Switch seamlessly between phone, tablet, laptop, and TV without losing your place.",
        "icon": "globe",
    },
    {
        "title": "Create profiles for kids",
        "description": "Dedicated family profiles with age-appropriate collections and simple parental controls.",
        "icon": "users",
    },
]

FAQ_ITEMS = [
    {
        "question": "What is Netflix?",
        "answer": (
            "Netflix (Django Project) is a streaming entertainment web platform built with Django, "
            "offering curated original series, sci-fi thrillers, feature films, and documentaries."
        ),
    },
    {
        "question": "How much does a membership cost?",
        "answer": (
            "Plans start at $6.99/month for Basic with Ads, $15.49/month for Standard ad-free Full HD, "
            "and $22.99/month for Premium 4K Ultra HD."
        ),
    },
    {
        "question": "Where can I watch?",
        "answer": (
            "Sign in with your Netflix account from any web browser, smart TV, tablet, or smartphone "
            "and pick up right where you left off."
        ),
    },
    {
        "question": "How do I cancel or switch plans?",
        "answer": (
            "There are no long-term contracts. You can upgrade, downgrade, or cancel online anytime "
            "with zero cancellation fees."
        ),
    },
    {
        "question": "Can I save titles to watch later?",
        "answer": (
            "Yes. Open any title page from the Home or Browse catalog and click Add to My List to "
            "save it to your personal watchlist."
        ),
    },
]


def _watchlist_owner_filter(request) -> dict:
    """Return the WatchlistItem filter kwargs for the current user or anonymous session."""
    if request.user.is_authenticated:
        return {"user": request.user}
    if not request.session.session_key:
        request.session.create()
    return {"session_key": request.session.session_key}


def _safe_next_url(request, fallback: str) -> str:
    """Validate a redirect target from POST/GET parameters against allowed hosts."""
    target = request.POST.get("next") or request.GET.get("next") or ""
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return fallback


def home(request):
    """Render the Netflix landing page at the root URL."""
    trending_titles = MediaTitle.objects.filter(trending_rank__isnull=False).order_by("trending_rank")[:6]
    featured_title = MediaTitle.objects.filter(is_featured=True).first() or MediaTitle.objects.first()
    genres = list(MediaTitle.objects.values_list("genre", flat=True).distinct().order_by("genre"))
    context = {
        "trending_titles": trending_titles,
        "featured_title": featured_title,
        "genres": genres,
        "join_reasons": JOIN_REASONS,
        "faqs": FAQ_ITEMS,
    }
    return render(request, "home.html", context)


def browse(request):
    """Render the searchable and filterable catalog page."""
    query = request.GET.get("q", "").strip()
    selected_genre = request.GET.get("genre", "").strip()
    selected_type = request.GET.get("type", "").strip()
    mylist_only = request.GET.get("mylist", "").strip() == "1"

    titles = MediaTitle.objects.all()
    if query:
        titles = titles.filter(
            Q(title__icontains=query)
            | Q(tagline__icontains=query)
            | Q(genre__icontains=query)
            | Q(cast__icontains=query)
        )
    if selected_genre:
        titles = titles.filter(genre__iexact=selected_genre)
    if selected_type in {MediaTitle.TYPE_MOVIE, MediaTitle.TYPE_SERIES}:
        titles = titles.filter(media_type=selected_type)

    owner_filter = _watchlist_owner_filter(request)
    watchlist_ids = set(
        WatchlistItem.objects.filter(**owner_filter).values_list("media_title_id", flat=True)
    )
    if mylist_only:
        titles = titles.filter(id__in=watchlist_ids)

    genres = list(MediaTitle.objects.values_list("genre", flat=True).distinct().order_by("genre"))
    context = {
        "titles": titles,
        "genres": genres,
        "selected_genre": selected_genre,
        "selected_type": selected_type,
        "query": query,
        "mylist_only": mylist_only,
        "watchlist_ids": watchlist_ids,
    }
    return render(request, "browse.html", context)


def title_detail(request, slug: str):
    """Render full details, preview modal, watchlist toggle, and related picks for one title."""
    title = get_object_or_404(MediaTitle, slug=slug)
    owner_filter = _watchlist_owner_filter(request)
    in_watchlist = WatchlistItem.objects.filter(media_title=title, **owner_filter).exists()

    related_titles = list(MediaTitle.objects.filter(genre=title.genre).exclude(pk=title.pk)[:4])
    if len(related_titles) < 4:
        excluded_ids = [title.pk] + [item.pk for item in related_titles]
        extras = list(MediaTitle.objects.exclude(pk__in=excluded_ids)[: 4 - len(related_titles)])
        related_titles.extend(extras)

    context = {
        "title": title,
        "in_watchlist": in_watchlist,
        "related_titles": related_titles,
    }
    return render(request, "detail.html", context)


def toggle_watchlist(request, slug: str):
    """Add or remove a title from the current user's or session's watchlist."""
    title = get_object_or_404(MediaTitle, slug=slug)
    if request.method == "POST":
        owner_filter = _watchlist_owner_filter(request)
        existing = WatchlistItem.objects.filter(media_title=title, **owner_filter)
        if existing.exists():
            existing.delete()
            messages.info(request, f'Removed "{title.title}" from My List.')
        else:
            WatchlistItem.objects.create(media_title=title, **owner_filter)
            messages.success(request, f'Added "{title.title}" to My List.')
    return redirect(_safe_next_url(request, f"/title/{title.slug}/"))


def plans(request):
    """Render subscription plans, About Netflix info, and the support contact form."""
    errors = {}
    form_data = {"name": "", "email": "", "topic": "Membership & Billing", "message": ""}

    if request.method == "POST":
        form_data = {
            "name": request.POST.get("name", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "topic": request.POST.get("topic", "").strip() or "General Inquiry",
            "message": request.POST.get("message", "").strip(),
        }
        if not form_data["name"]:
            errors["name"] = "Please enter your name."
        if not form_data["email"]:
            errors["email"] = "Please enter your email address."
        else:
            try:
                validate_email(form_data["email"])
            except ValidationError:
                errors["email"] = "Please enter a valid email address."
        if not form_data["message"]:
            errors["message"] = "Please enter your message or question."

        if not errors:
            ContactInquiry.objects.create(**form_data)
            messages.success(
                request,
                "Thank you! Your inquiry has been received and our support team will reply soon.",
            )
            return redirect("plans")
        messages.error(request, "Please correct the highlighted fields below.")

    context = {
        "plans": STREAMING_PLANS,
        "errors": errors,
        "form_data": form_data,
        "topics": [
            "Membership & Billing",
            "Streaming Quality & Devices",
            "Account & Sign In Help",
            "Content Suggestion",
        ],
    }
    return render(request, "plans.html", context)


def login_view(request):
    """Authenticate an existing user via username or email and password."""
    if request.user.is_authenticated:
        return redirect("browse")

    errors = {}
    identifier = ""
    if request.method == "POST":
        identifier = request.POST.get("identifier", "").strip()
        password = request.POST.get("password", "")

        if not identifier:
            errors["identifier"] = "Email or username is required."
        if not password:
            errors["password"] = "Password is required."

        if not errors:
            matched_user = (
                User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier))
                .order_by("id")
                .first()
            )
            auth_username = matched_user.username if matched_user else identifier
            user = authenticate(request, username=auth_username, password=password)
            if user is not None:
                login(request, user)
                display_name = user.first_name or user.username
                messages.success(request, f"Welcome back, {display_name}!")
                return redirect(_safe_next_url(request, "/browse/"))
            errors["non_field"] = "Invalid email/username or password. Please try again."
            messages.error(request, "Sign in failed. Please check your credentials.")

    return render(request, "login.html", {"errors": errors, "identifier": identifier})


def signup_view(request):
    """Register a new user with server-side validation and Django password hashing."""
    if request.user.is_authenticated:
        return redirect("browse")

    errors = {}
    form_data = {
        "full_name": "",
        "username": "",
        "email": request.GET.get("email", "").strip(),
        "plan": request.GET.get("plan", "standard").strip() or "standard",
    }

    if request.method == "POST":
        form_data = {
            "full_name": request.POST.get("full_name", "").strip(),
            "username": request.POST.get("username", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "plan": request.POST.get("plan", "standard").strip() or "standard",
        }
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not form_data["full_name"]:
            errors["full_name"] = "Full name is required."
        if not form_data["username"]:
            errors["username"] = "Username is required."
        elif " " in form_data["username"]:
            errors["username"] = "Username cannot contain spaces."
        elif User.objects.filter(username__iexact=form_data["username"]).exists():
            errors["username"] = "That username is already taken."

        if not form_data["email"]:
            errors["email"] = "Email address is required."
        else:
            try:
                validate_email(form_data["email"])
            except ValidationError:
                errors["email"] = "Please enter a valid email address."
            else:
                if User.objects.filter(email__iexact=form_data["email"]).exists():
                    errors["email"] = "An account with this email already exists."

        if not password:
            errors["password"] = "Password is required."
        elif len(password) < 6:
            errors["password"] = "Password must be at least 6 characters long."

        if not confirm_password:
            errors["confirm_password"] = "Please confirm your password."
        elif password and password != confirm_password:
            errors["confirm_password"] = "Passwords do not match."

        if not errors:
            name_parts = form_data["full_name"].split(maxsplit=1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ""
            user = User.objects.create_user(
                username=form_data["username"],
                email=form_data["email"],
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            login(request, user)
            messages.success(
                request,
                f"Account created! Welcome to Netflix, {user.first_name or user.username}.",
            )
            return redirect("browse")
        messages.error(request, "Please fix the errors below to complete your sign up.")

    return render(
        request,
        "signup.html",
        {"errors": errors, "form_data": form_data, "plans": STREAMING_PLANS},
    )


def logout_view(request):
    """Log out the authenticated user on POST and redirect home."""
    if request.method == "POST":
        logout(request)
        messages.info(request, "You have been signed out.")
    return redirect("home")
