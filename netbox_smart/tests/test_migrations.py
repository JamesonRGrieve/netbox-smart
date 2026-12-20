# SPDX-License-Identifier: AGPL-3.0-or-later
"""The 0002 seed: each existing report with a capture time becomes the first reading (real DB, no mocks)."""

from __future__ import annotations

from datetime import datetime, timezone
from importlib import import_module
from typing import Any

from dcim.models import Manufacturer
from django.apps import apps
from django.test import TestCase
from netbox_inventory.models import Asset, InventoryItemType

from netbox_smart.models import SmartReading, SmartReport

seed_from_reports: Any = import_module("netbox_smart.migrations.0002_smartreading").seed_from_reports
T1 = datetime(2026, 6, 30, 12, 0, tzinfo=timezone.utc)


class SeedFromReportsTest(TestCase):
    undated: Asset
    dated: Asset

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
        cls.dated = Asset.objects.create(inventoryitem_type=iit, serial="SEED-1", status="stored")
        cls.undated = Asset.objects.create(inventoryitem_type=iit, serial="SEED-2", status="stored")
        # bulk_create skips save(), as rows written before 0002 were: no readings yet.
        SmartReport.objects.bulk_create(
            [
                SmartReport(asset=cls.dated, overall="PASSED", reallocated_sectors=61, captured_at=T1),
                SmartReport(asset=cls.undated, overall="PASSED"),
            ]
        )

    def test_seeds_dated_reports_only(self) -> None:
        self.assertFalse(SmartReading.objects.exists())
        seed_from_reports(apps, None)
        reading = SmartReading.objects.get()
        self.assertEqual(
            (reading.asset_id, reading.captured_at, reading.overall, reading.reallocated_sectors),
            (self.dated.pk, T1, "PASSED", 61),
        )

    def test_rerun_adds_nothing(self) -> None:
        seed_from_reports(apps, None)
        seed_from_reports(apps, None)
        self.assertEqual(SmartReading.objects.count(), 1)
