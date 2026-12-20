# SPDX-License-Identifier: AGPL-3.0-or-later
"""UI view tests against a real DB + real test client (no mocks)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dcim.models import Manufacturer
from django.db.models import Model
from netbox_inventory.models import Asset, InventoryItemType
from utilities.testing import ViewTestCases

from netbox_smart.models import SmartReading, SmartReport

T1 = datetime(2026, 6, 30, 12, 0, tzinfo=timezone.utc)
T2 = datetime(2026, 11, 1, 20, 30, tzinfo=timezone.utc)


def _assets(*serials: str) -> list[Asset]:
    mfr = Manufacturer.objects.create(name="ACME", slug="acme")
    iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
    return [Asset.objects.create(inventoryitem_type=iit, serial=s, status="stored") for s in serials]


class SmartReadingViewTest(
    ViewTestCases.GetObjectViewTestCase,
    ViewTestCases.GetObjectChangelogViewTestCase,
    ViewTestCases.CreateObjectViewTestCase,
    ViewTestCases.EditObjectViewTestCase,
    ViewTestCases.DeleteObjectViewTestCase,
    ViewTestCases.ListObjectsViewTestCase,
    ViewTestCases.BulkDeleteObjectsViewTestCase,
):
    form_data: Any
    model: type[Model] = SmartReading

    def _get_base_url(self):
        return "plugins:netbox_smart:smartreading_{}"

    @classmethod
    def setUpTestData(cls) -> None:
        (asset,) = _assets("RVIEW-1")
        SmartReading.objects.bulk_create(
            [
                SmartReading(asset=asset, captured_at=datetime(2026, m, 1, tzinfo=timezone.utc), overall="PASSED")
                for m in (1, 2, 3)
            ]
        )
        cls.form_data = {"asset": asset.pk, "captured_at": T2, "overall": "PASSED", "reallocated_sectors": 61}


class SmartReportViewTest(ViewTestCases.GetObjectViewTestCase, ViewTestCases.ListObjectsViewTestCase):
    model: type[Model] = SmartReport

    def _get_base_url(self):
        return "plugins:netbox_smart:smartreport_{}"

    @classmethod
    def setUpTestData(cls) -> None:
        assets = _assets("RPT-1", "RPT-2", "RPT-3")
        for a in assets:
            SmartReport.objects.create(asset=a, overall="PASSED", reallocated_sectors=61, captured_at=T1)
        report = SmartReport.objects.get(asset=assets[0])
        report.reallocated_sectors, report.captured_at = 64, T2
        report.save()
        cls.report = report

    def test_history_panel(self) -> None:
        self.add_permissions("netbox_smart.view_smartreport")
        r = self.client.get(self.report.get_absolute_url())
        self.assertHttpStatus(r, 200)
        self.assertContains(r, "All 2 readings")
        self.assertContains(r, f"?asset_id={self.report.asset_id}")
        self.assertEqual([row.record.reallocated_sectors for row in r.context["readings_table"].rows], [64, 61])
