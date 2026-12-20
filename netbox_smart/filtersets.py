# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import django_filters
from django.db.models import Q
from netbox.filtersets import NetBoxModelFilterSet
from netbox_inventory.models import Asset

from .choices import SmartOverallChoices
from .models import SmartReading, SmartReport

if TYPE_CHECKING:
    from django.db.models import QuerySet


class SmartReportFilterSet(NetBoxModelFilterSet):
    # Explicit FK filter: django-filter does NOT derive `<fk>_id` from a bare FK in Meta.fields.
    asset_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="asset", queryset=Asset.objects.all(), label="Asset (ID)"
    )
    overall: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=SmartOverallChoices)

    class Meta:
        model: type[SmartReport] = SmartReport
        fields: tuple[str, ...] = ("id", "temperature_c", "power_on_hours", "wear_percent", "last_self_test")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(asset__serial__icontains=value) | Q(asset__name__icontains=value) | Q(last_self_test__icontains=value)
        )


class SmartReadingFilterSet(NetBoxModelFilterSet):
    asset_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="asset", queryset=Asset.objects.all(), label="Asset (ID)"
    )
    overall: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=SmartOverallChoices)

    class Meta:
        model: type[SmartReading] = SmartReading
        fields: tuple[str, ...] = (
            "id",
            "captured_at",
            "temperature_c",
            "power_on_hours",
            "reallocated_sectors",
            "pending_sectors",
            "uncorrectable",
            "crc_errors",
            "grown_defects",
            "non_medium_errors",
            "wear_percent",
            "last_self_test",
        )

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(
            Q(asset__serial__icontains=value) | Q(asset__name__icontains=value) | Q(last_self_test__icontains=value)
        )
