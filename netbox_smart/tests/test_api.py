# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST API CRUD tests against a real DB + real API client (no mocks)."""
from dcim.models import Manufacturer
from netbox_inventory.models import Asset, InventoryItemType
from utilities.testing import APIViewTestCases
from netbox_smart.models import SmartReport


class _CRUD(
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    pass


class SmartReportAPITest(_CRUD):
    model = SmartReport
    brief_fields = ["asset", "display", "id", "overall", "url"]
    bulk_update_data = {"overall": "FAILING"}

    @classmethod
    def setUpTestData(cls):
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")

        def assets(prefix, count):
            return [
                Asset.objects.create(inventoryitem_type=iit, serial=f"{prefix}{i}", status="stored")
                for i in range(count)
            ]

        SmartReport.objects.bulk_create([
            SmartReport(asset=a, overall="PASSED", temperature_c=30 + i)
            for i, a in enumerate(assets("SEX", 3))
        ])
        fresh = assets("SNEW", 3)  # asset is OneToOne -> each created report needs a free asset
        cls.create_data = [
            {"asset": fresh[0].pk, "overall": "PASSED", "temperature_c": 41, "power_on_hours": 10},
            {"asset": fresh[1].pk, "overall": "FAILING", "reallocated_sectors": 5},
            {"asset": fresh[2].pk, "overall": "UNKNOWN", "wear_percent": 12, "total_tb_written": "3.500"},
        ]
