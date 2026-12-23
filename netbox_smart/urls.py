# SPDX-License-Identifier: AGPL-3.0-or-later
from django.urls import URLPattern, path
from netbox.views.generic import ObjectChangeLogView, ObjectJournalView

from . import models, views
from .bulk import bulk_for_lists

urlpatterns: list[URLPattern] = [
    path("reports/", views.SmartReportListView.as_view(), name="smartreport_list"),
    path("reports/add/", views.SmartReportEditView.as_view(), name="smartreport_add"),
    path("reports/delete/", views.SmartReportBulkDeleteView.as_view(), name="smartreport_bulk_delete"),
    path("reports/<int:pk>/", views.SmartReportView.as_view(), name="smartreport"),
    path("reports/<int:pk>/edit/", views.SmartReportEditView.as_view(), name="smartreport_edit"),
    path("reports/<int:pk>/delete/", views.SmartReportDeleteView.as_view(), name="smartreport_delete"),
    path(
        "reports/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="smartreport_changelog",
        kwargs={"model": models.SmartReport},
    ),
    path(
        "reports/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="smartreport_journal",
        kwargs={"model": models.SmartReport},
    ),
    path("readings/", views.SmartReadingListView.as_view(), name="smartreading_list"),
    path("readings/add/", views.SmartReadingEditView.as_view(), name="smartreading_add"),
    path("readings/delete/", views.SmartReadingBulkDeleteView.as_view(), name="smartreading_bulk_delete"),
    path("readings/<int:pk>/", views.SmartReadingView.as_view(), name="smartreading"),
    path("readings/<int:pk>/edit/", views.SmartReadingEditView.as_view(), name="smartreading_edit"),
    path("readings/<int:pk>/delete/", views.SmartReadingDeleteView.as_view(), name="smartreading_delete"),
    path(
        "readings/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="smartreading_changelog",
        kwargs={"model": models.SmartReading},
    ),
    path(
        "readings/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="smartreading_journal",
        kwargs={"model": models.SmartReading},
    ),
]
urlpatterns += bulk_for_lists(urlpatterns)
