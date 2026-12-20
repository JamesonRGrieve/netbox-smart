# SPDX-License-Identifier: AGPL-3.0-or-later
"""Backfill SmartReport objects from the legacy netbox_inventory.Asset SMART custom fields.

Idempotent (upsert keyed on the asset). ``--dry-run`` writes nothing; ``--deprecate-fields`` then
deletes the legacy ``smart_*`` CustomField definitions. Hardware-identity custom fields
(drive_model/firmware/media/capacity) are left untouched."""

from __future__ import annotations

from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_datetime
from netbox_inventory.models import Asset

from netbox_smart.models import SmartReport

# Legacy Asset custom-field name -> SmartReport model field.
FIELD_MAP = {
    "smart_overall": "overall",
    "smart_temperature_c": "temperature_c",
    "smart_power_on_hours": "power_on_hours",
    "smart_power_cycles": "power_cycles",
    "smart_reallocated_sectors": "reallocated_sectors",
    "smart_pending_sectors": "pending_sectors",
    "smart_uncorrectable": "uncorrectable",
    "smart_crc_errors": "crc_errors",
    "smart_wear_percent": "wear_percent",
    "smart_total_tb_written": "total_tb_written",
    "smart_last_self_test": "last_self_test",
    "smart_captured_at": "captured_at",
}


class Command(BaseCommand):
    help = "Backfill SmartReport objects from legacy Asset SMART custom fields (idempotent upsert)."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--dry-run", action="store_true", help="Report only; write nothing.")
        parser.add_argument(
            "--deprecate-fields",
            action="store_true",
            help="After backfill, delete the legacy smart_* CustomField definitions.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        dry_run = options["dry_run"]
        created = updated = skipped = 0
        for asset in Asset.objects.all():
            values = self._extract(asset.custom_field_data or {})
            if not values:
                skipped += 1
                continue
            if dry_run:
                exists = SmartReport.objects.filter(asset=asset).exists()
                self.stdout.write(
                    f"[dry-run] {'update' if exists else 'create'} SmartReport for {asset} ({len(values)} fields)"
                )
                updated += 1 if exists else 0
                created += 0 if exists else 1
                continue
            _, was_created = SmartReport.objects.update_or_create(asset=asset, defaults=values)
            created += 1 if was_created else 0
            updated += 0 if was_created else 1
        self.stdout.write(
            self.style.SUCCESS(
                f"SMART backfill: {created} created, {updated} updated, {skipped} skipped (no SMART data)."
            )
        )
        if options["deprecate_fields"]:
            self._deprecate(dry_run)

    @staticmethod
    def _extract(custom_field_data: dict[str, Any]) -> dict[str, Any]:
        values: dict[str, Any] = {}
        for cf_name, field in FIELD_MAP.items():
            val = custom_field_data.get(cf_name)
            if val is None or val == "":
                continue
            if field == "captured_at":
                val = parse_datetime(val) if isinstance(val, str) else val
                if val is None:
                    continue
            values[field] = val
        return values

    def _deprecate(self, dry_run: bool) -> None:
        from extras.models import CustomField

        qs = CustomField.objects.filter(name__in=list(FIELD_MAP.keys()))
        count = qs.count()
        if dry_run:
            self.stdout.write(f"[dry-run] would delete {count} legacy SMART CustomField definitions.")
            return
        qs.delete()
        self.stdout.write(self.style.SUCCESS(f"Deleted {count} legacy SMART CustomField definitions."))
