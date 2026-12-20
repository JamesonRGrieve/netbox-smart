# SPDX-License-Identifier: AGPL-3.0-or-later
"""SMART health models: the latest reading per physical drive (Asset), and every reading taken."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from django.db import models
from django.urls import reverse
from netbox.models import NetBoxModel

from .choices import SmartOverallChoices

if TYPE_CHECKING:
    from datetime import datetime
    from decimal import Decimal


def reading_time(captured_at: Any) -> str:
    """``captured_at`` as a title shows it: to the minute, in the server's time zone."""
    return f"{captured_at.astimezone():%Y-%m-%d %H:%M}"


class SmartMetrics(NetBoxModel):
    """The values one smartctl run reports. Some apply only to certain media (reallocated/pending
    sectors = HDD; wear_percent = SSD) and are left null when not reported."""

    overall: models.CharField[str] = models.CharField(
        max_length=8, choices=SmartOverallChoices, blank=True, help_text="smartctl overall-health."
    )
    temperature_c: models.IntegerField[int | None] = models.IntegerField(
        null=True, blank=True, help_text="Current temperature (°C)."
    )
    power_on_hours: models.BigIntegerField[int | None] = models.BigIntegerField(null=True, blank=True)
    power_cycles: models.BigIntegerField[int | None] = models.BigIntegerField(null=True, blank=True)
    reallocated_sectors: models.BigIntegerField[int | None] = models.BigIntegerField(
        null=True, blank=True, help_text="ATA attr 5 (HDD)."
    )
    pending_sectors: models.BigIntegerField[int | None] = models.BigIntegerField(
        null=True, blank=True, help_text="ATA attr 197 (HDD)."
    )
    uncorrectable: models.BigIntegerField[int | None] = models.BigIntegerField(
        null=True, blank=True, help_text="ATA attr 198 (HDD) or NVMe media_errors."
    )
    crc_errors: models.BigIntegerField[int | None] = models.BigIntegerField(
        null=True, blank=True, help_text="ATA attr 199 (HDD)."
    )
    grown_defects: models.BigIntegerField[int | None] = models.BigIntegerField(
        null=True, blank=True, help_text="SCSI grown defect list length (SAS)."
    )
    non_medium_errors: models.BigIntegerField[int | None] = models.BigIntegerField(
        null=True, blank=True, help_text="SCSI non-medium error count (SAS)."
    )
    wear_percent: models.IntegerField[int | None] = models.IntegerField(
        null=True, blank=True, help_text="SSD wear indicator / life (vendor-specific)."
    )
    total_tb_written: models.DecimalField[Decimal | None] = models.DecimalField(
        max_digits=14, decimal_places=3, null=True, blank=True, help_text="Lifetime TB written."
    )
    last_self_test: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="Last self-test status."
    )

    # The metric fields, in order: what a reading copies from the report.
    METRIC_FIELDS = (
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
    )

    class Meta:
        abstract = True

    def get_overall_color(self) -> str | None:
        return SmartOverallChoices.colors.get(self.overall)


class SmartReport(SmartMetrics):
    """The latest SMART snapshot for a drive. 1:1 with the ``netbox-inventory`` Asset; deleting the
    Asset deletes the report (it only describes the drive). Every save with a ``captured_at`` also
    records that reading in the drive's history (``SmartReading``)."""

    asset: models.OneToOneField[Any] = models.OneToOneField(
        "netbox_inventory.Asset",
        on_delete=models.CASCADE,
        related_name="smart_report",
        help_text="The physical drive (netbox-inventory Asset) this SMART snapshot describes.",
    )
    captured_at: models.DateTimeField[datetime | None] = models.DateTimeField(
        null=True, blank=True, help_text="When this snapshot was taken (smartctl run time)."
    )
    asset_id: int

    class Meta(SmartMetrics.Meta):
        ordering: ClassVar[list[str]] = ["asset"]
        verbose_name = "SMART Report"

    def __str__(self) -> str:
        return f"SMART: {self.asset}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_smart:smartreport", args=[self.pk])

    def save(self, *args: Any, **kwargs: Any) -> None:
        super().save(*args, **kwargs)
        if self.captured_at is not None:
            SmartReading.record(self)

    @property
    def readings(self) -> models.QuerySet[SmartReading]:
        """This drive's history, newest first."""
        return SmartReading.objects.filter(asset_id=self.asset_id).order_by("-captured_at")


class SmartReading(SmartMetrics):
    """One SMART reading of a drive at ``captured_at``: the history behind its ``SmartReport``.
    One per drive per capture time; recording the same capture again overwrites it."""

    asset: models.ForeignKey[Any] = models.ForeignKey(
        "netbox_inventory.Asset",
        on_delete=models.CASCADE,
        related_name="smart_readings",
        help_text="The physical drive (netbox-inventory Asset) this reading is of.",
    )
    captured_at: models.DateTimeField[datetime] = models.DateTimeField(
        help_text="When this reading was taken (smartctl run time)."
    )
    asset_id: int

    class Meta(SmartMetrics.Meta):
        ordering: ClassVar[list[str]] = ["asset", "-captured_at"]
        verbose_name = "SMART Reading"
        constraints: ClassVar[tuple[models.UniqueConstraint, ...]] = (
            models.UniqueConstraint(
                fields=["asset", "captured_at"], name="netbox_smart_smartreading_unique_asset_captured_at"
            ),
        )

    def __str__(self) -> str:
        return f"SMART: {self.asset} @ {reading_time(self.captured_at)}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_smart:smartreading", args=[self.pk])

    @classmethod
    def record(cls, report: SmartReport) -> SmartReading:
        """Store ``report``'s current values as the reading at its ``captured_at``."""
        values = {f: getattr(report, f) for f in cls.METRIC_FIELDS}
        reading, _ = cls.objects.update_or_create(
            asset_id=report.asset_id, captured_at=report.captured_at, defaults=values
        )
        return reading
