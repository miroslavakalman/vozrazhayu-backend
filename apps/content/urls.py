from rest_framework.routers import SimpleRouter

from .api import ActViewSet

router = SimpleRouter()
router.register("acts", ActViewSet, basename="act")
urlpatterns = router.urls
