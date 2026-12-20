# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import Any

from netbox.api.serializers import NetBoxModelSerializer
from rest_framework import serializers

from ..models import SmartReading, SmartReport


class SmartReportSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_smart-api:smartreport-detail")
    # `asset` is left as the default PK-related field (decoupled from inventory's serializer).

    class Meta:
        model: type[SmartReport] = SmartReport
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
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
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "asset", "overall")


class SmartReadingSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_smart-api:smartreading-detail")

    class Meta:
        model: type[SmartReading] = SmartReading
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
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
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "asset", "captured_at", "overall")
