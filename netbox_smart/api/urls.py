# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.routers import NetBoxRouter

from . import views

app_name = "netbox_smart"

router: NetBoxRouter = NetBoxRouter()
router.register("reports", views.SmartReportViewSet)
router.register("readings", views.SmartReadingViewSet)

urlpatterns = router.urls
