# SPDX-License-Identifier: AGPL-3.0-or-later
"""Backfill management-command tests against a real DB (no mocks)."""

from __future__ import annotations

from io import StringIO

from dcim.models import Manufacturer
from django.core.management import call_command
from django.test import TestCase
from extras.models import CustomField
from netbox_inventory.models import Asset, InventoryItemType

from netbox_smart.models import SmartReport


class BackfillSmartCommandTest(TestCase):
    a_without: Asset
    a_with: Asset

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
        cls.a_with = Asset.objects.create(
            inventoryitem_type=iit,
            serial="BF-1",
            status="stored",
            custom_field_data={
                "smart_overall": "PASSED",
                "smart_temperature_c": 40,
                "smart_power_on_hours": 12345,
                "smart_wear_percent": 7,
                "smart_total_tb_written": 3.5,
                "smart_captured_at": "2026-06-01T12:00:00Z",
                "drive_model": "Samsung PM1733",  # hardware identity — must be ignored
            },
        )
        cls.a_without = Asset.objects.create(
            inventoryitem_type=iit,
            serial="BF-2",
            status="stored",
            custom_field_data={"drive_model": "ignored"},
        )

    def _run(self, *args: str) -> str:
        out = StringIO()
        call_command("backfill_smart_from_inventory", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_writes_nothing(self) -> None:
        self._run("--dry-run")
        self.assertEqual(SmartReport.objects.count(), 0)

    def test_backfill_creates_report(self) -> None:
        self._run()
        self.assertEqual(SmartReport.objects.count(), 1)
        r = SmartReport.objects.get(asset=self.a_with)
        self.assertEqual(r.overall, "PASSED")
        self.assertEqual(r.temperature_c, 40)
        self.assertEqual(r.power_on_hours, 12345)
        self.assertEqual(r.wear_percent, 7)
        self.assertIsNotNone(r.captured_at)

    def test_skips_assets_without_smart_data(self) -> None:
        self._run()
        self.assertFalse(SmartReport.objects.filter(asset=self.a_without).exists())

    def test_idempotent_upsert(self) -> None:
        self._run()
        self._run()
        self.assertEqual(SmartReport.objects.count(), 1)

    def test_deprecate_fields(self) -> None:
        CustomField.objects.create(name="smart_overall", type="text")
        CustomField.objects.create(name="smart_temperature_c", type="integer")
        self._run("--deprecate-fields")
        self.assertFalse(CustomField.objects.filter(name__startswith="smart_").exists())

    def test_unparseable_capture_time_is_left_unset(self) -> None:
        asset = Asset.objects.create(
            inventoryitem_type=self.a_with.inventoryitem_type,
            serial="BF-3",
            status="stored",
            custom_field_data={"smart_overall": "FAILING", "smart_captured_at": "not a date"},
        )
        self._run()
        report = SmartReport.objects.get(asset=asset)
        self.assertEqual(report.overall, "FAILING")
        self.assertIsNone(report.captured_at)

    def test_dry_run_deprecate_fields_keeps_the_definitions(self) -> None:
        CustomField.objects.create(name="smart_overall", type="text")
        out = self._run("--dry-run", "--deprecate-fields")
        self.assertIn("would delete 1 legacy SMART CustomField definitions", out)
        self.assertTrue(CustomField.objects.filter(name="smart_overall").exists())
