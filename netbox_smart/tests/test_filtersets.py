# SPDX-License-Identifier: AGPL-3.0-or-later
"""FilterSet tests against a real DB (no mocks)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from dcim.models import Manufacturer
from django.test import TestCase
from netbox_inventory.models import Asset, InventoryItemType

from netbox_smart.choices import SmartOverallChoices
from netbox_smart.filtersets import SmartReadingFilterSet, SmartReportFilterSet
from netbox_smart.models import SmartReading, SmartReport

if TYPE_CHECKING:
    from utilities.querysets import RestrictedQuerySet

T1 = datetime(2026, 6, 30, 12, 0, tzinfo=timezone.utc)
T2 = datetime(2026, 11, 1, 20, 30, tzinfo=timezone.utc)


class SmartReportFilterSetTest(TestCase):
    a1: Asset
    queryset: RestrictedQuerySet[SmartReport, SmartReport] = SmartReport.objects.all()

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
        cls.a1 = Asset.objects.create(inventoryitem_type=iit, serial="FILT-1", status="stored")
        a2 = Asset.objects.create(inventoryitem_type=iit, serial="FILT-2", status="stored")
        a3 = Asset.objects.create(inventoryitem_type=iit, serial="FILT-3", status="stored")
        SmartReport.objects.create(
            asset=cls.a1, overall=SmartOverallChoices.PASSED, last_self_test="Completed without error"
        )
        SmartReport.objects.create(asset=a2, overall=SmartOverallChoices.FAILING)
        SmartReport.objects.create(asset=a3, overall=SmartOverallChoices.PASSED)

    def test_asset_id(self) -> None:
        self.assertEqual(SmartReportFilterSet({"asset_id": [self.a1.pk]}, self.queryset).qs.count(), 1)

    def test_overall(self) -> None:
        self.assertEqual(SmartReportFilterSet({"overall": [SmartOverallChoices.PASSED]}, self.queryset).qs.count(), 2)

    def test_search(self) -> None:
        self.assertEqual(SmartReportFilterSet({"q": "FILT-2"}, self.queryset).qs.count(), 1)
        self.assertEqual(SmartReportFilterSet({"q": "without error"}, self.queryset).qs.count(), 1)


class SmartReadingFilterSetTest(TestCase):
    a1: Asset
    queryset: RestrictedQuerySet[SmartReading, SmartReading] = SmartReading.objects.all()

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
        cls.a1 = Asset.objects.create(inventoryitem_type=iit, serial="RFILT-1", status="stored")
        a2 = Asset.objects.create(inventoryitem_type=iit, serial="RFILT-2", status="stored")
        SmartReading.objects.bulk_create(
            [
                SmartReading(asset=cls.a1, captured_at=T1, overall="PASSED", reallocated_sectors=61),
                SmartReading(asset=cls.a1, captured_at=T2, overall="PASSED", reallocated_sectors=64),
                SmartReading(asset=a2, captured_at=T2, overall="FAILING", reallocated_sectors=0),
            ]
        )

    def _count(self, params: dict[str, Any]) -> int:
        return SmartReadingFilterSet(params, self.queryset).qs.count()

    def test_asset_id(self) -> None:
        self.assertEqual(self._count({"asset_id": [self.a1.pk]}), 2)

    def test_overall(self) -> None:
        self.assertEqual(self._count({"overall": ["FAILING"]}), 1)

    def test_captured_at_range(self) -> None:
        self.assertEqual(self._count({"captured_at__gte": [T2]}), 2)
        self.assertEqual(self._count({"captured_at__lt": [T2]}), 1)

    def test_counter_threshold(self) -> None:
        self.assertEqual(self._count({"reallocated_sectors__gt": [61]}), 1)

    def test_search(self) -> None:
        self.assertEqual(self._count({"q": "RFILT-2"}), 1)
