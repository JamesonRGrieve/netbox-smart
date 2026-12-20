# SPDX-License-Identifier: AGPL-3.0-or-later
from django import forms
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from netbox_inventory.models import Asset
from utilities.forms.fields import (
    DynamicModelChoiceField,
    DynamicModelMultipleChoiceField,
    TagFilterField,
)
from utilities.forms.rendering import FieldSet

from .choices import SmartOverallChoices
from .models import SmartReading, SmartReport


class SmartReportForm(NetBoxModelForm):
    asset: DynamicModelChoiceField = DynamicModelChoiceField(queryset=Asset.objects.all())

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("asset", "overall", "captured_at", name="Report"),
        FieldSet("temperature_c", "power_on_hours", "power_cycles", "last_self_test", name="General"),
        FieldSet("reallocated_sectors", "pending_sectors", "uncorrectable", "crc_errors", name="HDD attributes"),
        FieldSet("grown_defects", "non_medium_errors", name="SAS counters"),
        FieldSet("wear_percent", "total_tb_written", name="SSD endurance"),
    )

    class Meta:
        model: type[SmartReport] = SmartReport
        fields: tuple[str, ...] = (
            "asset",
            "overall",
            "temperature_c",
            "power_on_hours",
            "power_cycles",
            "reallocated_sectors",
            "pending_sectors",
            "uncorrectable",
            "crc_errors",
            "grown_defects",
            "non_medium_errors",
            "wear_percent",
            "total_tb_written",
            "last_self_test",
            "captured_at",
            "tags",
        )


class SmartReportFilterForm(NetBoxModelFilterSetForm):
    model: type[SmartReport] = SmartReport
    asset_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Asset.objects.all(), required=False, label="Asset"
    )
    overall: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=SmartOverallChoices, required=False)
    tag: TagFilterField = TagFilterField(SmartReport)


class SmartReadingForm(NetBoxModelForm):
    asset: DynamicModelChoiceField = DynamicModelChoiceField(queryset=Asset.objects.all())

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("asset", "overall", "captured_at", name="Reading"),
        FieldSet("temperature_c", "power_on_hours", "power_cycles", "last_self_test", name="General"),
        FieldSet("reallocated_sectors", "pending_sectors", "uncorrectable", "crc_errors", name="HDD attributes"),
        FieldSet("grown_defects", "non_medium_errors", name="SAS counters"),
        FieldSet("wear_percent", "total_tb_written", name="SSD endurance"),
    )

    class Meta:
        model: type[SmartReading] = SmartReading
        fields: tuple[str, ...] = (
            "asset",
            "captured_at",
            "overall",
            "temperature_c",
            "power_on_hours",
            "power_cycles",
            "reallocated_sectors",
            "pending_sectors",
            "uncorrectable",
            "crc_errors",
            "grown_defects",
            "non_medium_errors",
            "wear_percent",
            "total_tb_written",
            "last_self_test",
            "tags",
        )


class SmartReadingFilterForm(NetBoxModelFilterSetForm):
    model: type[SmartReading] = SmartReading
    asset_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Asset.objects.all(), required=False, label="Asset"
    )
    overall: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=SmartOverallChoices, required=False)
    tag: TagFilterField = TagFilterField(SmartReading)
