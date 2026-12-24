# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

import django_tables2 as tables
from netbox.tables import NetBoxTable, columns

from .models import SmartReading, SmartReport

if TYPE_CHECKING:
    from collections.abc import Sequence

    from django.db.models import Model


class SmartReportTable(NetBoxTable):
    asset: tables.Column = tables.Column(linkify=True)
    overall: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_smart:smartreport_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = SmartReport
        fields: Sequence[str] = (
            "pk",
            "id",
            "asset",
            "overall",
            "temperature_c",
            "power_on_hours",
            "power_cycles",
            "reallocated_sectors",
            "pending_sectors",
            "uncorrectable",
            "crc_errors",
            "grown_defects",
            "non_medium_errors",
            "wear_percent",
            "total_tb_written",
            "last_self_test",
            "captured_at",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = (
            "id",
            "asset",
            "overall",
            "temperature_c",
            "power_on_hours",
            "wear_percent",
            "captured_at",
        )


class SmartReadingTable(NetBoxTable):
    asset: tables.Column = tables.Column(linkify=True)
    captured_at: tables.DateTimeColumn = tables.DateTimeColumn(linkify=True)
    overall: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_smart:smartreading_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = SmartReading
        fields: Sequence[str] = (
            "pk",
            "id",
            "asset",
            "captured_at",
            "overall",
            "temperature_c",
            "power_on_hours",
            "power_cycles",
            "reallocated_sectors",
            "pending_sectors",
            "uncorrectable",
            "crc_errors",
            "grown_defects",
            "non_medium_errors",
            "wear_percent",
            "total_tb_written",
            "last_self_test",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = (
            "asset",
            "captured_at",
            "overall",
            "temperature_c",
            "power_on_hours",
            "reallocated_sectors",
            "pending_sectors",
            "uncorrectable",
            "crc_errors",
            "grown_defects",
            "non_medium_errors",
            "wear_percent",
        )
