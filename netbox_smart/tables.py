# SPDX-License-Identifier: AGPL-3.0-or-later
import django_tables2 as tables
from netbox.tables import NetBoxTable, columns
from .models import SmartReport


class SmartReportTable(NetBoxTable):
    asset = tables.Column(linkify=True)
    overall = columns.ChoiceFieldColumn()
    tags = columns.TagColumn(url_name="plugins:netbox_smart:smartreport_list")

    class Meta(NetBoxTable.Meta):
        model = SmartReport
        fields = (
            "pk", "id", "asset", "overall", "temperature_c", "power_on_hours", "power_cycles",
            "reallocated_sectors", "pending_sectors", "uncorrectable", "crc_errors",
            "wear_percent", "total_tb_written", "last_self_test", "captured_at",
            "tags", "created", "last_updated",
        )
        default_columns = (
            "asset", "overall", "temperature_c", "power_on_hours", "wear_percent", "captured_at",
        )
