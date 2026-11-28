from django.contrib import admin

from .models import PaymentEvent, Plan, Subscription


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "price_cents", "max_streams", "max_resolution", "is_active")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "status", "provider", "updated_at")
    list_filter = ("status", "provider", "plan")


@admin.register(PaymentEvent)
class PaymentEventAdmin(admin.ModelAdmin):
    list_display = ("provider_event_id", "event_type", "signature_valid", "processed_at")
    readonly_fields = ("provider_event_id", "event_type", "payload_summary", "signature_valid", "processed_at")
