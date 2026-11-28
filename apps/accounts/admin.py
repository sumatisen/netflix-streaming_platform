from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("email", "username", "first_name", "email_verified", "auth_provider", "is_staff")
    search_fields = ("email", "username", "first_name", "last_name")
    fieldsets = UserAdmin.fieldsets + (
        ("Aura Membership & Auth", {"fields": ("email_verified", "auth_provider", "google_sub", "avatar_url")}),
    )
