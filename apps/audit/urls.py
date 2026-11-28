from django.urls import path

from . import views

urlpatterns = [
    path("", views.staff_dashboard_view, name="dashboard"),
    path("titles/new/", views.staff_title_edit_view, name="title_new"),
    path("titles/<slug:slug>/", views.staff_title_edit_view, name="title_edit"),
    path("titles/<slug:slug>/status/", views.staff_title_publish_view, name="title_status"),
    path("titles/<slug:slug>/assets/", views.staff_register_asset_view, name="title_asset"),
    path("audit/", views.staff_audit_log_view, name="audit_log"),
    path("support/", views.staff_support_lookup_view, name="support_lookup"),
]
