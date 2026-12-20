# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model tests against a real DB (no mocks)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from dcim.models import Manufacturer
from django.test import TestCase
from netbox_inventory.models import Asset, InventoryItemType

from netbox_smart.choices import SmartOverallChoices
from netbox_smart.models import SmartReading, SmartReport

T1 = datetime(2026, 6, 30, 12, 0, tzinfo=timezone.utc)
T2 = datetime(2026, 11, 1, 20, 30, tzinfo=timezone.utc)


class SmartReportModelTest(TestCase):
    iit: InventoryItemType

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        cls.iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")

    def _asset(self, serial: str) -> Asset:
        return Asset.objects.create(inventoryitem_type=self.iit, serial=serial, status="stored")

    def test_create_str_url_color(self) -> None:
        asset = self._asset("SR-1")
        r = SmartReport.objects.create(
            asset=asset, overall=SmartOverallChoices.PASSED, temperature_c=38, power_on_hours=1000
        )
        self.assertEqual(str(r), f"SMART: {asset}")
        self.assertIn("/plugins/smart/reports/", r.get_absolute_url())
        self.assertEqual(r.get_overall_color(), "green")

    def test_one_to_one_per_asset(self) -> None:
        asset = self._asset("SR-2")
        SmartReport.objects.create(asset=asset, overall=SmartOverallChoices.PASSED)
        from django.db import transaction
        from django.db.utils import IntegrityError

        with self.assertRaises(IntegrityError), transaction.atomic():
            SmartReport.objects.create(asset=asset, overall=SmartOverallChoices.FAILING)

    def test_cascade_on_asset_delete(self) -> None:
        asset = self._asset("SR-3")
        r = SmartReport.objects.create(asset=asset, overall=SmartOverallChoices.PASSED)
        pk = r.pk
        asset.delete()
        self.assertFalse(SmartReport.objects.filter(pk=pk).exists())


class SmartReadingHistoryTest(TestCase):
    """Every report save with a capture time is kept as a reading; the same capture is overwritten."""

    asset: Asset

    iit: InventoryItemType

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        cls.iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")

    def setUp(self) -> None:
        self.asset = Asset.objects.create(inventoryitem_type=self.iit, serial="HIST-1", status="stored")

    def test_report_without_capture_time_records_nothing(self) -> None:
        SmartReport.objects.create(asset=self.asset, overall=SmartOverallChoices.PASSED)
        self.assertFalse(SmartReading.objects.exists())

    def test_each_capture_is_kept(self) -> None:
        r = SmartReport.objects.create(asset=self.asset, overall="PASSED", reallocated_sectors=61, captured_at=T1)
        r.reallocated_sectors, r.captured_at = 64, T2
        r.save()
        self.assertEqual(list(r.readings.values_list("captured_at", "reallocated_sectors")), [(T2, 64), (T1, 61)])
        self.assertEqual(SmartReport.objects.get(pk=r.pk).reallocated_sectors, 64)

    def test_same_capture_overwrites(self) -> None:
        r = SmartReport.objects.create(asset=self.asset, overall="PASSED", temperature_c=40, captured_at=T1)
        r.temperature_c = 45
        r.save()
        self.assertEqual(list(r.readings.values_list("temperature_c", flat=True)), [45])

    def test_reading_copies_every_metric(self) -> None:
        values = {
            "overall": "FAILING",
            "temperature_c": 41,
            "power_on_hours": 50000,
            "power_cycles": 90,
            "reallocated_sectors": 23,
            "pending_sectors": 2,
            "uncorrectable": 33,
            "crc_errors": 1,
            "grown_defects": 30,
            "non_medium_errors": 44390901,
            "wear_percent": 4,
            "total_tb_written": Decimal("12.500"),
            "last_self_test": "Completed",
        }
        r = SmartReport.objects.create(asset=self.asset, captured_at=T1, **values)
        reading = r.readings.get()
        self.assertEqual({f: getattr(reading, f) for f in SmartReading.METRIC_FIELDS}, values)
        self.assertEqual(str(reading), f"SMART: {self.asset} @ {T1.astimezone():%Y-%m-%d %H:%M}")
        self.assertIn("/plugins/smart/readings/", reading.get_absolute_url())
        self.assertEqual(reading.get_overall_color(), "red")

    def test_one_reading_per_asset_and_capture(self) -> None:
        SmartReading.objects.create(asset=self.asset, captured_at=T1)
        from django.db import transaction
        from django.db.utils import IntegrityError

        with self.assertRaises(IntegrityError), transaction.atomic():
            SmartReading.objects.create(asset=self.asset, captured_at=T1)

    def test_history_outlives_report_not_asset(self) -> None:
        r = SmartReport.objects.create(asset=self.asset, overall="PASSED", captured_at=T1)
        r.delete()
        self.assertEqual(SmartReading.objects.filter(asset=self.asset).count(), 1)
        self.asset.delete()
        self.assertFalse(SmartReading.objects.exists())
