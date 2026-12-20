# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored: adds SmartReading (per-drive SMART history) and seeds it with one reading per existing
# SmartReport that has a captured_at, so every drive's history starts at its last-known snapshot.
from __future__ import annotations

from typing import TYPE_CHECKING

import django.db.models.deletion
import taggit.managers
import utilities.json
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.backends.base.schema import BaseDatabaseSchemaEditor
    from django.db.migrations.operations.base import Operation
    from django.db.migrations.state import StateApps

METRIC_FIELDS = (
    "overall", "temperature_c", "power_on_hours", "power_cycles", "reallocated_sectors",
    "pending_sectors", "uncorrectable", "crc_errors", "wear_percent", "total_tb_written",
    "last_self_test",
)


def seed_from_reports(apps: StateApps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    SmartReport = apps.get_model("netbox_smart", "SmartReport")
    SmartReading = apps.get_model("netbox_smart", "SmartReading")
    SmartReading.objects.bulk_create(
        [
            SmartReading(asset_id=r.asset_id, captured_at=r.captured_at, **{f: getattr(r, f) for f in METRIC_FIELDS})
            for r in SmartReport.objects.exclude(captured_at=None)
        ],
        ignore_conflicts=True,
    )


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("extras", "0001_initial"),
        ("netbox_inventory", "__first__"),
        ("netbox_smart", "0001_initial"),
    ]
    operations: list[Operation] = [
        migrations.CreateModel(
            name="SmartReading",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("created", models.DateTimeField(auto_now_add=True, blank=True, null=True)),
                ("last_updated", models.DateTimeField(auto_now=True, blank=True, null=True)),
                ("custom_field_data", models.JSONField(blank=True, default=dict, encoder=utilities.json.CustomFieldJSONEncoder)),
                ("overall", models.CharField(blank=True, max_length=8)),
                ("temperature_c", models.IntegerField(blank=True, null=True)),
                ("power_on_hours", models.BigIntegerField(blank=True, null=True)),
                ("power_cycles", models.BigIntegerField(blank=True, null=True)),
                ("reallocated_sectors", models.BigIntegerField(blank=True, null=True)),
                ("pending_sectors", models.BigIntegerField(blank=True, null=True)),
                ("uncorrectable", models.BigIntegerField(blank=True, null=True)),
                ("crc_errors", models.BigIntegerField(blank=True, null=True)),
                ("wear_percent", models.IntegerField(blank=True, null=True)),
                ("total_tb_written", models.DecimalField(blank=True, decimal_places=3, max_digits=14, null=True)),
                ("last_self_test", models.CharField(blank=True, max_length=255)),
                ("captured_at", models.DateTimeField()),
                ("asset", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="smart_readings", to="netbox_inventory.asset")),
                ("tags", taggit.managers.TaggableManager(through="extras.TaggedItem", to="extras.Tag")),
            ],
            options={"verbose_name": "SMART Reading", "ordering": ["asset", "-captured_at"]},
        ),
        migrations.AddConstraint(
            model_name="smartreading",
            constraint=models.UniqueConstraint(
                fields=("asset", "captured_at"), name="netbox_smart_smartreading_unique_asset_captured_at"
            ),
        ),
        migrations.RunPython(seed_from_reports, migrations.RunPython.noop),
    ]
