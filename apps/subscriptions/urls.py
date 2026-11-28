from django.urls import path

from . import views

urlpatterns = [
    path("plans/", views.plans_overview_view, name="plans"),
    path("checkout/<slug:slug>/", views.checkout_view, name="checkout"),
    path("cancel/", views.cancel_subscription_view, name="cancel"),
    path("webhook/", views.webhook_view, name="webhook"),
]
