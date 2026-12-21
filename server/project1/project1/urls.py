from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.permissions import AllowAny
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from notifications.views import ContactSupportView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path("api/token/", TokenObtainPairView.as_view(permission_classes=[AllowAny]), name="token_obtain"),
    path("api/token/refresh/", TokenRefreshView.as_view(permission_classes=[AllowAny]), name="token_refresh"),

    # OpenAPI Schema & Docs
    path("api/schema/", SpectacularAPIView.as_view(permission_classes=[AllowAny]), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[AllowAny]), name="swagger-ui"),

    # Apps
    path("api/accounts/", include("accounts.urls")),
    path("api/cases/", include("cases.urls")),
    path("api/appointments/", include("appointments.urls")),
    path("api/billing/", include("billing.urls")),
    path("api/chat/", include("chat.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/contact/", ContactSupportView.as_view(), name="contact_support"),
    path("api/dashboard/", include("dashboard.urls")),
    path("api/hearings/", include("hearings.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
