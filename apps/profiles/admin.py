from django.contrib import admin

from .models import ViewerProfile


@admin.register(ViewerProfile)
class ViewerProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "maturity_level", "is_kids", "reduce_motion", "created_at")
    list_filter = ("is_kids", "maturity_level")
