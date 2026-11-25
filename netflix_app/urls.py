from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("browse/", views.browse, name="browse"),
    path("title/<slug:slug>/", views.title_detail, name="detail"),
    path("title/<slug:slug>/watchlist/", views.toggle_watchlist, name="toggle_watchlist"),
    path("plans/", views.plans, name="plans"),
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("logout/", views.logout_view, name="logout"),
]

