from django.contrib import admin

from .models import (
    AudioTrack,
    Credit,
    CuratedCollection,
    Episode,
    Genre,
    MediaAsset,
    Person,
    Season,
    SubtitleTrack,
    Title,
    TitleGenre,
)


class TitleGenreInline(admin.TabularInline):
    model = TitleGenre
    extra = 1


class CreditInline(admin.TabularInline):
    model = Credit
    extra = 1


class MediaAssetInline(admin.TabularInline):
    model = MediaAsset
    extra = 0


@admin.register(Title)
class TitleAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "status", "maturity_rating", "release_year", "is_featured", "popularity_score")
    list_filter = ("status", "kind", "maturity_rating", "language", "is_featured")
    search_fields = ("title", "alternate_title", "description")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [TitleGenreInline, CreditInline, MediaAssetInline]


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ("series", "season_number", "title")


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ("series", "season", "episode_number", "title", "is_published")


@admin.register(CuratedCollection)
class CuratedCollectionAdmin(admin.ModelAdmin):
    list_display = ("title", "display_order", "is_active")
    prepopulated_fields = {"slug": ("title",)}


admin.site.register(MediaAsset)
admin.site.register(SubtitleTrack)
admin.site.register(AudioTrack)
