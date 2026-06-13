# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model tests against a real DB (no mocks)."""
from dcim.models import Manufacturer
from django.test import TestCase
from netbox_inventory.models import Asset, InventoryItemType
from netbox_smart.choices import SmartOverallChoices
from netbox_smart.models import SmartReport


class SmartReportModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        cls.iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")

    def _asset(self, serial):
        return Asset.objects.create(inventoryitem_type=self.iit, serial=serial, status="stored")

    def test_create_str_url_color(self):
        asset = self._asset("SR-1")
        r = SmartReport.objects.create(
            asset=asset, overall=SmartOverallChoices.PASSED, temperature_c=38, power_on_hours=1000
        )
        self.assertEqual(str(r), f"SMART: {asset}")
        self.assertIn("/plugins/smart/reports/", r.get_absolute_url())
        self.assertEqual(r.get_overall_color(), "green")

    def test_one_to_one_per_asset(self):
        asset = self._asset("SR-2")
        SmartReport.objects.create(asset=asset, overall=SmartOverallChoices.PASSED)
        from django.db import transaction
        from django.db.utils import IntegrityError

        with self.assertRaises(IntegrityError), transaction.atomic():
            SmartReport.objects.create(asset=asset, overall=SmartOverallChoices.FAILING)

    def test_cascade_on_asset_delete(self):
        asset = self._asset("SR-3")
        r = SmartReport.objects.create(asset=asset, overall=SmartOverallChoices.PASSED)
        pk = r.pk
        asset.delete()
        self.assertFalse(SmartReport.objects.filter(pk=pk).exists())
