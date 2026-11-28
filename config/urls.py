from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.accounts import views as account_views
from apps.subscriptions import views as subscription_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", account_views.login_view, name="login"),
    path("signup/", account_views.register_view, name="signup"),
    path("plans/", subscription_views.plans_overview_view, name="plans"),
    path("", include(("apps.catalog.urls", "catalog"), namespace="catalog")),
    path("accounts/", include(("apps.accounts.urls", "accounts"), namespace="accounts")),
    path("profiles/", include(("apps.profiles.urls", "profiles"), namespace="profiles")),
    path("watch/", include(("apps.playback.urls", "playback"), namespace="playback")),
    path("lists/", include(("apps.watchlist.urls", "watchlist"), namespace="watchlist")),
    path("billing/", include(("apps.subscriptions.urls", "subscriptions"), namespace="subscriptions")),
    path("support/", include(("apps.support.urls", "support"), namespace="support")),
    path("staff/", include(("apps.audit.urls", "staff"), namespace="staff")),
    path("", include(("apps.core.urls", "core"), namespace="core")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
