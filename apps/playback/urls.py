from django.urls import path

from . import views

urlpatterns = [
    path("history/", views.history_list_view, name="history"),
    path("history/<int:history_id>/delete/", views.delete_history_item_view, name="delete_history"),
    path("stream/<int:asset_id>/", views.stream_media_view, name="stream"),
    path("subtitles/<int:track_id>/", views.stream_subtitle_view, name="subtitle"),
    path("progress/<slug:slug>/", views.save_progress_view, name="progress"),
    path("<slug:slug>/", views.player_view, name="player"),
]
