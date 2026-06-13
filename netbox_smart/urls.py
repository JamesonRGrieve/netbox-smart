# SPDX-License-Identifier: AGPL-3.0-or-later
from django.urls import path
from netbox.views.generic import ObjectChangeLogView, ObjectJournalView
from . import models, views

urlpatterns = [
    path("reports/", views.SmartReportListView.as_view(), name="smartreport_list"),
    path("reports/add/", views.SmartReportEditView.as_view(), name="smartreport_add"),
    path("reports/delete/", views.SmartReportBulkDeleteView.as_view(), name="smartreport_bulk_delete"),
    path("reports/<int:pk>/", views.SmartReportView.as_view(), name="smartreport"),
    path("reports/<int:pk>/edit/", views.SmartReportEditView.as_view(), name="smartreport_edit"),
    path("reports/<int:pk>/delete/", views.SmartReportDeleteView.as_view(), name="smartreport_delete"),
    path("reports/<int:pk>/changelog/", ObjectChangeLogView.as_view(), name="smartreport_changelog", kwargs={"model": models.SmartReport}),
    path("reports/<int:pk>/journal/", ObjectJournalView.as_view(), name="smartreport_journal", kwargs={"model": models.SmartReport}),
]
