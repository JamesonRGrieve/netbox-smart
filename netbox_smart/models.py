# SPDX-License-Identifier: AGPL-3.0-or-later
"""SMART health snapshot model: one latest reading per physical drive (Asset), overwrite-in-place."""
from django.db import models
from django.urls import reverse
from netbox.models import NetBoxModel
from .choices import SmartOverallChoices


class SmartReport(NetBoxModel):
    """The latest SMART snapshot for a drive. 1:1 with the ``netbox-inventory`` Asset; deleting the
    Asset deletes the report (it only describes the drive). Some fields apply only to certain media
    (reallocated/pending sectors = HDD; wear_percent = SSD) and are left null when not reported."""

    asset = models.OneToOneField(
        "netbox_inventory.Asset",
        on_delete=models.CASCADE,
        related_name="smart_report",
        help_text="The physical drive (netbox-inventory Asset) this SMART snapshot describes.",
    )
    overall = models.CharField(
        max_length=8, choices=SmartOverallChoices, blank=True, help_text="smartctl overall-health."
    )
    temperature_c = models.IntegerField(null=True, blank=True, help_text="Current temperature (°C).")
    power_on_hours = models.BigIntegerField(null=True, blank=True)
    power_cycles = models.BigIntegerField(null=True, blank=True)
    reallocated_sectors = models.BigIntegerField(null=True, blank=True, help_text="ATA attr 5 (HDD).")
    pending_sectors = models.BigIntegerField(null=True, blank=True, help_text="ATA attr 197 (HDD).")
    uncorrectable = models.BigIntegerField(
        null=True, blank=True, help_text="ATA attr 198 (HDD) or NVMe media_errors."
    )
    crc_errors = models.BigIntegerField(null=True, blank=True, help_text="ATA attr 199 (HDD).")
    wear_percent = models.IntegerField(
        null=True, blank=True, help_text="SSD wear indicator / life (vendor-specific)."
    )
    total_tb_written = models.DecimalField(
        max_digits=14, decimal_places=3, null=True, blank=True, help_text="Lifetime TB written."
    )
    last_self_test = models.CharField(max_length=255, blank=True, help_text="Last self-test status.")
    captured_at = models.DateTimeField(
        null=True, blank=True, help_text="When this snapshot was taken (smartctl run time)."
    )

    class Meta:
        ordering = ["asset"]
        verbose_name = "SMART Report"

    def __str__(self):
        return f"SMART: {self.asset}"

    def get_absolute_url(self):
        return reverse("plugins:netbox_smart:smartreport", args=[self.pk])

    def get_overall_color(self):
        return SmartOverallChoices.colors.get(self.overall)
