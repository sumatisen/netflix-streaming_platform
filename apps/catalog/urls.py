from django.urls import path

from . import views

urlpatterns = [
    path("", views.landing_view, name="landing"),
    path("browse/", views.browse_view, name="browse"),
    path("films/", views.kind_browse_view, {"kind": "film"}, name="films"),
    path("series/", views.kind_browse_view, {"kind": "series"}, name="series"),
    path("genres/<slug:slug>/", views.genre_detail_view, name="genre"),
    path("search/", views.search_view, name="search"),
    path("search/suggest/", views.search_suggest_api, name="search_suggest"),
    path("titles/<slug:slug>/", views.title_detail_view, name="detail"),
]
