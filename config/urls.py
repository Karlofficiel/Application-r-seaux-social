from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include(("core.urls", "core"), namespace="core")),
    path("", include("profiles.urls")),
    path("", include("social.urls")),
    path("", include("posts.urls")),
    path("", include("stories.urls")),
    path("", include("search.urls")),
    path("", include("messaging.urls")),
    path("", include("notifications.urls")),
    path("", include("dashboard_admin.urls")),
    path("", include("api.urls")),
]
handler404 = "core.views.not_found"
handler403 = "core.views.forbidden"
handler500 = "core.views.server_error"
