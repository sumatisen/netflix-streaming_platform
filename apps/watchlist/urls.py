from django.urls import path

from . import views

urlpatterns = [
    path("", views.my_list_view, name="mylist"),
    path("toggle/<slug:slug>/", views.toggle_watchlist_view, name="toggle"),
    path("collections/create/", views.create_collection_view, name="create_collection"),
    path("collections/<int:collection_id>/rename/", views.rename_collection_view, name="rename_collection"),
    path("collections/<int:collection_id>/delete/", views.delete_collection_view, name="delete_collection"),
    path("collections/<int:collection_id>/add/<slug:slug>/", views.add_to_collection_view, name="add_to_collection"),
]
