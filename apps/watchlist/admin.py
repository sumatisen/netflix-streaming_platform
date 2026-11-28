from django.contrib import admin

from .models import Collection, CollectionItem, WatchlistItem

admin.site.register(WatchlistItem)
admin.site.register(Collection)
admin.site.register(CollectionItem)
