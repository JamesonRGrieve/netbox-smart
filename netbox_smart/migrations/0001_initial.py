# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored initial migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_smart --check --dry-run   (on a dev/ephemeral NetBox)
from __future__ import annotations

from typing import TYPE_CHECKING

import django.db.models.deletion
import taggit.managers
import utilities.json
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    initial: bool = True
    dependencies: list[tuple[str, str]] = [
        ("extras", "0001_initial"),
        # Asset is created in netbox-inventory's FIRST migration; __first__ is name-agnostic
        # (this lab's is 0001_initial_prod; upstream is 0001_initial — a hard pin breaks one or the other).
        ("netbox_inventory", "__first__"),
    ]
    operations: list[Operation] = [
        migrations.CreateModel(
            name="SmartReport",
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
                ("captured_at", models.DateTimeField(blank=True, null=True)),
                ("asset", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="smart_report", to="netbox_inventory.asset")),
                ("tags", taggit.managers.TaggableManager(through="extras.TaggedItem", to="extras.Tag")),
            ],
            options={"verbose_name": "SMART Report", "ordering": ["asset"]},
        ),
    ]
