# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from netbox.views import generic

from . import filtersets, forms, models, tables

if TYPE_CHECKING:
    from django.http import HttpRequest
    from utilities.querysets import RestrictedQuerySet

# Readings shown on a report's page; the full history is the filtered readings list.
HISTORY_ROWS = 25


class SmartReportView(generic.ObjectView):
    queryset: RestrictedQuerySet[models.SmartReport, models.SmartReport] = models.SmartReport.objects.all()

    def get_extra_context(self, request: HttpRequest, instance: models.SmartReport) -> dict[str, Any]:
        del request
        readings = tables.SmartReadingTable(instance.readings[:HISTORY_ROWS], orderable=False)
        readings.columns.hide("asset")
        return {"readings_table": readings, "readings_count": instance.readings.count()}


class SmartReportListView(generic.ObjectListView):
    queryset: RestrictedQuerySet[models.SmartReport, models.SmartReport] = models.SmartReport.objects.all()
    table = tables.SmartReportTable
    filterset = filtersets.SmartReportFilterSet
    filterset_form = forms.SmartReportFilterForm


class SmartReportEditView(generic.ObjectEditView):
    queryset: RestrictedQuerySet[models.SmartReport, models.SmartReport] = models.SmartReport.objects.all()
    form = forms.SmartReportForm


class SmartReportDeleteView(generic.ObjectDeleteView):
    queryset: RestrictedQuerySet[models.SmartReport, models.SmartReport] = models.SmartReport.objects.all()


class SmartReportBulkDeleteView(generic.BulkDeleteView):
    queryset: RestrictedQuerySet[models.SmartReport, models.SmartReport] = models.SmartReport.objects.all()
    table = tables.SmartReportTable


class SmartReadingView(generic.ObjectView):
    queryset: RestrictedQuerySet[models.SmartReading, models.SmartReading] = models.SmartReading.objects.all()


class SmartReadingListView(generic.ObjectListView):
    queryset: RestrictedQuerySet[models.SmartReading, models.SmartReading] = models.SmartReading.objects.all()
    table = tables.SmartReadingTable
    filterset = filtersets.SmartReadingFilterSet
    filterset_form = forms.SmartReadingFilterForm


class SmartReadingEditView(generic.ObjectEditView):
    queryset: RestrictedQuerySet[models.SmartReading, models.SmartReading] = models.SmartReading.objects.all()
    form = forms.SmartReadingForm


class SmartReadingDeleteView(generic.ObjectDeleteView):
    queryset: RestrictedQuerySet[models.SmartReading, models.SmartReading] = models.SmartReading.objects.all()


class SmartReadingBulkDeleteView(generic.BulkDeleteView):
    queryset: RestrictedQuerySet[models.SmartReading, models.SmartReading] = models.SmartReading.objects.all()
    table = tables.SmartReadingTable
