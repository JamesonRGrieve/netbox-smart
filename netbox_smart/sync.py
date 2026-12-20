# SPDX-License-Identifier: AGPL-3.0-or-later
"""Copy the latest SMART readings from OpenObserve into NetBox.

The hypervisors' collector writes these Prometheus series (one set per drive, labelled by ``serial``),
which Alloy ships to OpenObserve:

- ``smart_metric{serial, field}``: a numeric value; ``field`` is a SmartReport field name;
- ``smart_passed{serial}``: 1 when smartctl's overall-health check passed, else 0;
- ``smart_captured_at_seconds{serial}``: when smartctl read the drive (Unix seconds).

Each drive is matched to its ``netbox_inventory.Asset`` by serial; its SmartReport is created or
updated, which records the reading in the drive's history. A drive whose capture time has not moved
since the last sync is left alone, so each sync adds at most one reading per drive.
"""

from __future__ import annotations

import base64
import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from netbox_inventory.models import Asset

from .choices import SmartOverallChoices
from .models import SmartMetrics, SmartReport

# Numeric fields the collector may report as `smart_metric{field=...}`.
NUMERIC_FIELDS = tuple(f for f in SmartMetrics.METRIC_FIELDS if f not in ("overall", "last_self_test"))
QUERIES = ("smart_metric", "smart_passed", "smart_captured_at_seconds")
# Environment of the NetBox services (the credential never lives in configuration).
ENV_PREFIX = "NETBOX_SMART_OPENOBSERVE_"


@dataclass(frozen=True)
class OpenObserveConfig:
    url: str
    organization: str
    username: str
    password: str

    @classmethod
    def from_env(cls, environ: Mapping[str, str] = os.environ) -> OpenObserveConfig | None:
        """The OpenObserve connection from the environment, or None when the sync is not configured."""
        values = {k: environ.get(ENV_PREFIX + k.upper(), "") for k in ("url", "username", "password")}
        if not all(values.values()):
            return None
        return cls(organization=environ.get(ENV_PREFIX + "ORGANIZATION", "default"), **values)


def fetch(config: OpenObserveConfig, timeout: float = 60) -> dict[str, list[dict[str, Any]]]:
    """The current value of each SMART series, as the Prometheus instant-query results."""
    token = base64.b64encode(f"{config.username}:{config.password}".encode()).decode()
    results: dict[str, list[dict[str, Any]]] = {}
    for query in QUERIES:
        url = f"{config.url.rstrip('/')}/api/{config.organization}/prometheus/api/v1/query?" + urlencode(
            {"query": query}
        )
        with urlopen(Request(url, headers={"Authorization": f"Basic {token}"}), timeout=timeout) as resp:
            body = json.load(resp)
        if body.get("status") != "success":
            raise RuntimeError(f"OpenObserve query {query!r} failed: {body.get('error', body)}")
        results[query] = body["data"]["result"]
    return results


@dataclass
class Drive:
    serial: str
    values: dict[str, Any] = field(default_factory=dict)
    captured_at: datetime | None = None


def parse(results: dict[str, list[dict[str, Any]]]) -> dict[str, Drive]:
    """Drives by serial from `fetch`'s results. A series without a serial, or a field the model does not
    have, is ignored; a drive without a capture time is dropped (its values cannot be dated)."""
    drives: dict[str, Drive] = {}

    def drive(sample: dict[str, Any]) -> Drive | None:
        # Whitespace runs collapse to one space, as the inventory stores serials ("Z1Y1TFQE 00009444UUH9").
        serial = " ".join(sample["metric"].get("serial", "").split())
        return drives.setdefault(serial, Drive(serial)) if serial else None

    for sample in results.get("smart_metric", []):
        name = sample["metric"].get("field")
        if (d := drive(sample)) is not None and name in NUMERIC_FIELDS:
            value = Decimal(sample["value"][1])
            d.values[name] = value if name == "total_tb_written" else int(value)
    for sample in results.get("smart_passed", []):
        if (d := drive(sample)) is not None:
            passed = Decimal(sample["value"][1]) == 1
            d.values["overall"] = SmartOverallChoices.PASSED if passed else SmartOverallChoices.FAILING
    for sample in results.get("smart_captured_at_seconds", []):
        if (d := drive(sample)) is not None:
            d.captured_at = datetime.fromtimestamp(int(Decimal(sample["value"][1])), tz=timezone.utc)
    return {s: d for s, d in drives.items() if d.captured_at is not None}


@dataclass
class SyncResult:
    created: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    unmatched: list[str] = field(default_factory=list)
    ambiguous: list[str] = field(default_factory=list)


def apply(drives: dict[str, Drive]) -> SyncResult:
    """Write each drive's reading to its asset's SmartReport. Serials with no asset, or with several,
    are reported and never guessed."""
    result = SyncResult()
    for serial, d in sorted(drives.items()):
        assets = list(Asset.objects.filter(serial=serial)[:2])
        if not assets:
            result.unmatched.append(serial)
            continue
        if len(assets) > 1:
            result.ambiguous.append(serial)
            continue
        report = SmartReport.objects.filter(asset=assets[0]).first()
        if report is not None and report.captured_at == d.captured_at:
            result.unchanged.append(serial)
            continue
        if report is None:
            report = SmartReport(asset=assets[0])
            result.created.append(serial)
        else:
            result.updated.append(serial)
        for name, value in d.values.items():
            setattr(report, name, value)
        report.captured_at = d.captured_at
        report.full_clean()
        report.save()
    return result
