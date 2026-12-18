# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.viewsets import NetBoxModelViewSet

from .. import filtersets
from ..models import SmartReading, SmartReport
from .serializers import SmartReadingSerializer, SmartReportSerializer


class SmartReportViewSet(NetBoxModelViewSet):
    queryset = SmartReport.objects.prefetch_related("asset", "tags")
    serializer_class = SmartReportSerializer
    filterset_class = filtersets.SmartReportFilterSet


class SmartReadingViewSet(NetBoxModelViewSet):
    queryset = SmartReading.objects.prefetch_related("asset", "tags")
    serializer_class = SmartReadingSerializer
    filterset_class = filtersets.SmartReadingFilterSet
