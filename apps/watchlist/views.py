from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.selectors import get_accessible_title_or_raise, published_titles_for_profile
from apps.core.security import is_ajax_request, safe_next_url
from apps.profiles.services import get_active_profile

from .models import Collection, CollectionItem, WatchlistItem


@login_required
def my_list_view(request):
    profile = get_active_profile(request)
    allowed = published_titles_for_profile(profile)
    items = WatchlistItem.objects.select_related("title").filter(profile=profile, title__in=allowed)
    collections = Collection.objects.prefetch_related("items__title").filter(profile=profile)
    return render(
        request,
        "watchlist/mylist.html",
        {"items": items, "collections": collections},
    )


@login_required
@require_POST
def toggle_watchlist_view(request, slug: str):
    profile = get_active_profile(request)
    title = get_accessible_title_or_raise(profile, slug)
    existing = WatchlistItem.objects.filter(profile=profile, title=title).first()

    if existing:
        existing.delete()
        in_list = False
        msg = f'Removed "{title.title}" from My List.'
    else:
        WatchlistItem.objects.get_or_create(profile=profile, title=title)
        in_list = True
        msg = f'Added "{title.title}" to My List.'

    if is_ajax_request(request):
        return JsonResponse({"ok": True, "in_watchlist": in_list, "message": msg})
    messages.info(request, msg)
    return redirect(safe_next_url(request, f"/titles/{title.slug}/"))


@login_required
@require_POST
def create_collection_view(request):
    profile = get_active_profile(request)
    name = request.POST.get("name", "").strip()
    if not name:
        messages.error(request, "Collection name cannot be empty.")
        return redirect("watchlist:mylist")
    col, created = Collection.objects.get_or_create(profile=profile, name=name[:80])
    if created:
        messages.success(request, f'Collection "{col.name}" created.')
    else:
        messages.info(request, f'Collection "{col.name}" already exists.')
    return redirect("watchlist:mylist")


@login_required
@require_POST
def rename_collection_view(request, collection_id: int):
    profile = get_active_profile(request)
    col = get_object_or_404(Collection, id=collection_id, profile=profile)
    new_name = request.POST.get("name", "").strip()
    if new_name:
        col.name = new_name[:80]
        col.save(update_fields=["name"])
        messages.success(request, "Collection renamed.")
    return redirect("watchlist:mylist")


@login_required
@require_POST
def delete_collection_view(request, collection_id: int):
    profile = get_active_profile(request)
    col = get_object_or_404(Collection, id=collection_id, profile=profile)
    col.delete()
    messages.info(request, f'Deleted collection "{col.name}". Titles themselves remain in the catalog.')
    return redirect("watchlist:mylist")


@login_required
@require_POST
def add_to_collection_view(request, collection_id: int, slug: str):
    profile = get_active_profile(request)
    col = get_object_or_404(Collection, id=collection_id, profile=profile)
    title = get_accessible_title_or_raise(profile, slug)
    CollectionItem.objects.get_or_create(collection=col, title=title)
    messages.success(request, f'Added "{title.title}" to {col.name}.')
    return redirect(safe_next_url(request, "/lists/"))
