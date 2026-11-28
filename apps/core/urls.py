from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health_check, name="health"),
    path("legal/privacy/", views.legal_page, {"doc_type": "privacy"}, name="privacy"),
    path("legal/terms/", views.legal_page, {"doc_type": "terms"}, name="terms"),
    path("legal/accessibility/", views.legal_page, {"doc_type": "accessibility"}, name="accessibility"),
    path("theme/toggle/", views.toggle_theme, name="toggle_theme"),
]
