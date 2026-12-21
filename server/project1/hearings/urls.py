from rest_framework.routers import DefaultRouter
from .views import HearingViewSet

router = DefaultRouter()
router.register(r'', HearingViewSet, basename='hearings')

urlpatterns = router.urls

