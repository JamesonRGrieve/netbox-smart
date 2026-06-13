# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.views import generic
from . import filtersets, forms, models, tables


class SmartReportView(generic.ObjectView):
    queryset = models.SmartReport.objects.all()


class SmartReportListView(generic.ObjectListView):
    queryset = models.SmartReport.objects.all()
    table = tables.SmartReportTable
    filterset = filtersets.SmartReportFilterSet
    filterset_form = forms.SmartReportFilterForm


class SmartReportEditView(generic.ObjectEditView):
    queryset = models.SmartReport.objects.all()
    form = forms.SmartReportForm


class SmartReportDeleteView(generic.ObjectDeleteView):
    queryset = models.SmartReport.objects.all()


class SmartReportBulkDeleteView(generic.BulkDeleteView):
    queryset = models.SmartReport.objects.all()
    table = tables.SmartReportTable
