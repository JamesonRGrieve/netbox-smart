# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST API CRUD tests against a real DB + real API client (no mocks)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, ClassVar

from dcim.models import Manufacturer
from django.db.models import Model
from django.urls import reverse
from netbox_inventory.models import Asset, InventoryItemType
from utilities.testing import APITestCase, APIViewTestCases

from netbox_smart.models import SmartReading, SmartReport

T1 = datetime(2026, 6, 30, 12, 0, tzinfo=timezone.utc)
T2 = datetime(2026, 11, 1, 20, 30, tzinfo=timezone.utc)


class _PluginAPI:
    """Plugin API views live under the `plugins-api:` namespace. A plain mixin, not a TestCase,
    so the runner never collects it as a model-less test class."""

    view_namespace: ClassVar[str] = "plugins-api:netbox_smart"


class SmartReportAPITest(
    _PluginAPI,
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    model: type[Model] = SmartReport
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["asset", "display", "id", "overall", "url"]
    bulk_update_data: ClassVar[Any] = {"overall": "FAILING"}

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")

        def assets(prefix: str, count: int) -> list[Asset]:
            return [
                Asset.objects.create(inventoryitem_type=iit, serial=f"{prefix}{i}", status="stored")
                for i in range(count)
            ]

        SmartReport.objects.bulk_create(
            [SmartReport(asset=a, overall="PASSED", temperature_c=30 + i) for i, a in enumerate(assets("SEX", 3))]
        )
        fresh = assets("SNEW", 3)  # asset is OneToOne -> each created report needs a free asset
        cls.create_data = [
            {"asset": fresh[0].pk, "overall": "PASSED", "temperature_c": 41, "power_on_hours": 10},
            {"asset": fresh[1].pk, "overall": "FAILING", "reallocated_sectors": 5},
            {"asset": fresh[2].pk, "overall": "UNKNOWN", "wear_percent": 12, "total_tb_written": Decimal("3.500")},
        ]


class SmartReadingAPITest(
    _PluginAPI,
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    model: type[Model] = SmartReading
    create_data: ClassVar[Any]
    brief_fields: ClassVar[Any] = ["asset", "captured_at", "display", "id", "overall", "url"]
    bulk_update_data: ClassVar[Any] = {"overall": "FAILING"}

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
        asset = Asset.objects.create(inventoryitem_type=iit, serial="RAPI-1", status="stored")
        SmartReading.objects.bulk_create(
            [
                SmartReading(asset=asset, captured_at=datetime(2026, m, 1, tzinfo=timezone.utc), overall="PASSED")
                for m in (1, 2, 3)
            ]
        )
        # Historical readings import through the API too; asset + captured_at is the only key.
        cls.create_data = [
            {"asset": asset.pk, "captured_at": T1, "overall": "PASSED", "reallocated_sectors": 61},
            {"asset": asset.pk, "captured_at": T2, "overall": "PASSED", "crc_errors": 1},
            {
                "asset": asset.pk,
                "captured_at": datetime(2026, 12, 1, tzinfo=timezone.utc),
                "overall": "UNKNOWN",
                "total_tb_written": Decimal("3.500"),
            },
        ]


class SmartReportHistoryAPITest(APITestCase):
    """A report written through the API leaves its reading behind (what the SMART reconciler does)."""

    def test_patch_with_new_capture_adds_reading(self) -> None:
        self.add_permissions("netbox_smart.add_smartreport", "netbox_smart.change_smartreport")
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
        asset = Asset.objects.create(inventoryitem_type=iit, serial="RAPI-2", status="stored")
        url = reverse("plugins-api:netbox_smart-api:smartreport-list")
        r = self.client.post(
            url,
            {"asset": asset.pk, "overall": "PASSED", "reallocated_sectors": 61, "captured_at": "2026-06-30T12:00:00Z"},
            format="json",
            **self.header,
        )
        self.assertEqual(r.status_code, 201, r.data)
        r = self.client.patch(
            reverse("plugins-api:netbox_smart-api:smartreport-detail", args=[r.data["id"]]),
            {"reallocated_sectors": 64, "captured_at": "2026-11-01T20:30:00Z"},
            format="json",
            **self.header,
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(
            list(
                SmartReading.objects.filter(asset=asset)
                .order_by("captured_at")
                .values_list("reallocated_sectors", flat=True)
            ),
            [61, 64],
        )
