from django.urls import path

from . import views

urlpatterns = [
    path("", views.select_profile_view, name="select"),
    path("create/", views.create_profile_view, name="create"),
    path("<int:profile_id>/edit/", views.edit_profile_view, name="edit"),
    path("<int:profile_id>/delete/", views.delete_profile_view, name="delete"),
    path("<int:profile_id>/switch/", views.switch_profile_view, name="switch"),
]
