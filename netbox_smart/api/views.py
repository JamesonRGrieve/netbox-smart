# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

from netbox.api.viewsets import NetBoxModelViewSet

from .. import filtersets
from ..models import SmartReading, SmartReport
from .serializers import SmartReadingSerializer, SmartReportSerializer

if TYPE_CHECKING:
    from utilities.querysets import RestrictedQuerySet


class SmartReportViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[SmartReport, SmartReport] = SmartReport.objects.prefetch_related("asset", "tags")
    serializer_class = SmartReportSerializer
    filterset_class = filtersets.SmartReportFilterSet


class SmartReadingViewSet(NetBoxModelViewSet):
    queryset: RestrictedQuerySet[SmartReading, SmartReading] = SmartReading.objects.prefetch_related("asset", "tags")
    serializer_class = SmartReadingSerializer
    filterset_class = filtersets.SmartReadingFilterSet
