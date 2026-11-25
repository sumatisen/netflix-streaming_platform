from django.contrib import admin

from .models import ContactInquiry, MediaTitle, WatchlistItem


@admin.register(MediaTitle)
class MediaTitleAdmin(admin.ModelAdmin):
    """Admin configuration for streaming catalog titles."""

    list_display = ("title", "media_type", "genre", "release_year", "trending_rank", "is_featured")
    list_filter = ("media_type", "genre", "is_featured")
    search_fields = ("title", "tagline", "cast", "creator")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(WatchlistItem)
class WatchlistItemAdmin(admin.ModelAdmin):
    """Admin configuration for saved watchlist entries."""

    list_display = ("media_title", "user", "session_key", "added_at")


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    """Admin configuration for support inquiries."""

    list_display = ("name", "email", "topic", "created_at")
    search_fields = ("name", "email", "topic")
