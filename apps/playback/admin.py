from django.contrib import admin

from .models import WatchHistory, WatchProgress


@admin.register(WatchProgress)
class WatchProgressAdmin(admin.ModelAdmin):
    list_display = ("profile", "title", "episode", "position_seconds", "completed", "updated_at")
    list_filter = ("completed",)


@admin.register(WatchHistory)
class WatchHistoryAdmin(admin.ModelAdmin):
    list_display = ("profile", "title", "episode", "watched_at")
