# SPDX-License-Identifier: AGPL-3.0-or-later
"""FilterSet tests against a real DB (no mocks)."""
from dcim.models import Manufacturer
from django.test import TestCase
from netbox_inventory.models import Asset, InventoryItemType
from netbox_smart.choices import SmartOverallChoices
from netbox_smart.filtersets import SmartReportFilterSet
from netbox_smart.models import SmartReport


class SmartReportFilterSetTest(TestCase):
    queryset = SmartReport.objects.all()

    @classmethod
    def setUpTestData(cls):
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
        cls.a1 = Asset.objects.create(inventoryitem_type=iit, serial="FILT-1", status="stored")
        a2 = Asset.objects.create(inventoryitem_type=iit, serial="FILT-2", status="stored")
        a3 = Asset.objects.create(inventoryitem_type=iit, serial="FILT-3", status="stored")
        SmartReport.objects.create(asset=cls.a1, overall=SmartOverallChoices.PASSED, last_self_test="Completed without error")
        SmartReport.objects.create(asset=a2, overall=SmartOverallChoices.FAILING)
        SmartReport.objects.create(asset=a3, overall=SmartOverallChoices.PASSED)

    def test_asset_id(self):
        self.assertEqual(SmartReportFilterSet({"asset_id": [self.a1.pk]}, self.queryset).qs.count(), 1)

    def test_overall(self):
        self.assertEqual(
            SmartReportFilterSet({"overall": [SmartOverallChoices.PASSED]}, self.queryset).qs.count(), 2
        )

    def test_search(self):
        self.assertEqual(SmartReportFilterSet({"q": "FILT-2"}, self.queryset).qs.count(), 1)
        self.assertEqual(SmartReportFilterSet({"q": "without error"}, self.queryset).qs.count(), 1)
