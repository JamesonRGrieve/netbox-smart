# SPDX-License-Identifier: AGPL-3.0-or-later
"""OpenObserve -> NetBox SMART sync, against a real DB (no mocks).

The end-to-end case talks to a real OpenObserve: set NETBOX_SMART_TEST_OPENOBSERVE_URL, _USERNAME and
_PASSWORD to a throwaway instance (the suite ingests its own series there)."""

import json
import logging
import os
import time
import unittest
from base64 import b64encode
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from unittest.mock import patch
from urllib.request import Request, urlopen

from core.choices import JobStatusChoices
from core.exceptions import JobFailed
from core.models import Job
from dcim.models import Manufacturer
from django.test import TestCase
from netbox_inventory.models import Asset, InventoryItemType

from netbox_smart import sync
from netbox_smart.jobs import SmartSyncJob
from netbox_smart.models import SmartReading, SmartReport
from netbox_smart.tests.fake_openobserve import FakeOpenObserve

T1 = datetime(2026, 11, 1, 20, 30, tzinfo=timezone.utc)
T2 = datetime(2026, 11, 2, 20, 30, tzinfo=timezone.utc)


def series(name: str, value: object, **labels: str) -> dict[str, Any]:
    """One Prometheus instant-query sample, as OpenObserve returns it."""
    return {"metric": {"__name__": name, "host": "backup", **labels}, "value": [time.time(), str(value)]}


def results(
    serial: str, captured_at: datetime, passed: int = 1, **fields: int | str
) -> dict[str, list[dict[str, Any]]]:
    return {
        "smart_metric": [series("smart_metric", v, serial=serial, field=f) for f, v in fields.items()],
        "smart_passed": [series("smart_passed", passed, serial=serial)],
        "smart_captured_at_seconds": [series("smart_captured_at_seconds", int(captured_at.timestamp()), serial=serial)],
    }


def merged(*parts: dict[str, list[dict[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {q: [] for q in sync.QUERIES}
    for part in parts:
        for q, samples in part.items():
            out[q] += samples
    return out


class _Assets(TestCase):
    iit: InventoryItemType
    sata: Asset
    sas: Asset

    @classmethod
    def setUpTestData(cls) -> None:
        mfr = Manufacturer.objects.create(name="ACME", slug="acme")
        cls.iit = InventoryItemType.objects.create(manufacturer=mfr, model="DM1", slug="dm1")
        cls.sata = Asset.objects.create(inventoryitem_type=cls.iit, serial="X3H7ED0KS", status="used")
        cls.sas = Asset.objects.create(inventoryitem_type=cls.iit, serial="YVKTVUGK", status="used")


class ConfigTest(TestCase):
    def test_unconfigured(self) -> None:
        self.assertIsNone(sync.OpenObserveConfig.from_env({}))
        self.assertIsNone(sync.OpenObserveConfig.from_env({"NETBOX_SMART_OPENOBSERVE_URL": "http://o2"}))

    def test_configured(self) -> None:
        env = {
            f"NETBOX_SMART_OPENOBSERVE_{k}": v for k, v in (("URL", "http://o2"), ("USERNAME", "u"), ("PASSWORD", "p"))
        }
        self.assertEqual(sync.OpenObserveConfig.from_env(env), sync.OpenObserveConfig("http://o2", "default", "u", "p"))
        env["NETBOX_SMART_OPENOBSERVE_ORGANIZATION"] = "zephyrex"
        config = sync.OpenObserveConfig.from_env(env)
        assert config is not None
        self.assertEqual(config.organization, "zephyrex")


class ParseTest(TestCase):
    def test_fields_types_and_overall(self) -> None:
        drives = sync.parse(
            results(
                "YVKTVUGK",
                T1,
                passed=1,
                grown_defects=30,
                non_medium_errors=0,
                temperature_c=32,
                total_tb_written="12.5",
                power_on_hours=14108,
            )
        )
        d = drives["YVKTVUGK"]
        self.assertEqual(d.captured_at, T1)
        self.assertEqual(
            d.values,
            {
                "grown_defects": 30,
                "non_medium_errors": 0,
                "temperature_c": 32,
                "total_tb_written": Decimal("12.5"),
                "power_on_hours": 14108,
                "overall": "PASSED",
            },
        )

    def test_serial_whitespace_is_normalised(self) -> None:
        drives = sync.parse(results("Z1Y1TFQE    00009444UUH9 ", T1, grown_defects=0))
        self.assertEqual(set(drives), {"Z1Y1TFQE 00009444UUH9"})

    def test_failing(self) -> None:
        self.assertEqual(sync.parse(results("S1", T1, passed=0))["S1"].values["overall"], "FAILING")

    def test_ignores_unknown_fields_missing_serials_and_undated_drives(self) -> None:
        r = results("S1", T1, reallocated_sectors=5, bogus=1)
        r["smart_metric"].append(series("smart_metric", 9, field="reallocated_sectors"))  # no serial
        r["smart_passed"].append(series("smart_passed", 0))  # no serial
        r["smart_captured_at_seconds"].append(series("smart_captured_at_seconds", 1))  # no serial
        r["smart_metric"].append(series("smart_metric", 9, serial="UNDATED", field="crc_errors"))
        drives = sync.parse(r)
        self.assertEqual(set(drives), {"S1"})
        self.assertEqual(drives["S1"].values, {"reallocated_sectors": 5, "overall": "PASSED"})


class ApplyTest(_Assets):
    def test_creates_then_updates_with_history(self) -> None:
        r = sync.apply(sync.parse(results("X3H7ED0KS", T1, reallocated_sectors=61)))
        self.assertEqual(r.created, ["X3H7ED0KS"])
        r = sync.apply(sync.parse(results("X3H7ED0KS", T2, reallocated_sectors=64)))
        self.assertEqual(r.updated, ["X3H7ED0KS"])
        report = SmartReport.objects.get(asset=self.sata)
        self.assertEqual((report.reallocated_sectors, report.captured_at), (64, T2))
        self.assertEqual(list(report.readings.values_list("reallocated_sectors", flat=True)), [64, 61])

    def test_same_capture_is_unchanged(self) -> None:
        sync.apply(sync.parse(results("YVKTVUGK", T1, grown_defects=30)))
        r = sync.apply(sync.parse(results("YVKTVUGK", T1, grown_defects=31)))
        self.assertEqual(r.unchanged, ["YVKTVUGK"])
        self.assertEqual(SmartReport.objects.get(asset=self.sas).grown_defects, 30)
        self.assertEqual(SmartReading.objects.filter(asset=self.sas).count(), 1)

    def test_keeps_fields_the_collector_does_not_report(self) -> None:
        SmartReport.objects.create(asset=self.sata, overall="PASSED", last_self_test="Completed", captured_at=T1)
        sync.apply(sync.parse(results("X3H7ED0KS", T2, temperature_c=30)))
        self.assertEqual(SmartReport.objects.get(asset=self.sata).last_self_test, "Completed")

    def test_unmatched_and_ambiguous_are_reported_not_written(self) -> None:
        # Serials are unique per item type, so the same serial on two drive models is the ambiguous case.
        other = InventoryItemType.objects.create(manufacturer=self.iit.manufacturer, model="DM2", slug="dm2")
        Asset.objects.create(inventoryitem_type=self.iit, serial="DUP", status="used")
        Asset.objects.create(inventoryitem_type=other, serial="DUP", status="used")
        r = sync.apply(sync.parse(merged(results("NOPE", T1), results("DUP", T1))))
        self.assertEqual((r.unmatched, r.ambiguous), (["NOPE"], ["DUP"]))
        self.assertFalse(SmartReport.objects.exists())


class FetchTest(TestCase):
    def test_returns_each_series_with_basic_auth(self) -> None:
        samples = results("S1", T1, reallocated_sectors=5)
        with FakeOpenObserve(samples) as server:
            fetched = sync.fetch(sync.OpenObserveConfig(server.url + "/", "default", "u", "p"))
        self.assertEqual(fetched, samples)
        token = b64encode(b"u:p").decode()
        self.assertEqual(
            server.requests,
            [("/api/default/prometheus/api/v1/query", f"Basic {token}")] * len(sync.QUERIES),
        )

    def test_error_status_raises(self) -> None:
        with FakeOpenObserve(error="boom") as server:
            config = sync.OpenObserveConfig(server.url, "default", "u", "p")
            with self.assertRaisesRegex(RuntimeError, "'smart_metric' failed: boom"):
                sync.fetch(config)


class SyncJobTest(_Assets):
    def _run(self, server: FakeOpenObserve) -> list[tuple[str, str]]:
        env = {
            "NETBOX_SMART_OPENOBSERVE_URL": server.url,
            "NETBOX_SMART_OPENOBSERVE_USERNAME": "u",
            "NETBOX_SMART_OPENOBSERVE_PASSWORD": "p",
        }
        job: Any = object.__new__(SmartSyncJob)
        job.logger = logging.getLogger("netbox_smart.tests.sync_job")
        with patch.dict(os.environ, env), self.assertLogs(job.logger, level="INFO") as logs:
            job.run()
        return [(r.levelname, r.getMessage()) for r in logs.records]

    def test_syncs_readings_and_warns_about_unknown_and_ambiguous_serials(self) -> None:
        other = InventoryItemType.objects.create(manufacturer=self.iit.manufacturer, model="DM2", slug="dm2")
        Asset.objects.create(inventoryitem_type=self.iit, serial="DUP", status="used")
        Asset.objects.create(inventoryitem_type=other, serial="DUP", status="used")
        samples = merged(results("X3H7ED0KS", T1, reallocated_sectors=61), results("NOPE", T1), results("DUP", T1))
        with FakeOpenObserve(samples) as server:
            logged = self._run(server)
        self.assertEqual(
            logged,
            [
                ("INFO", "created 1, updated 0, unchanged 0"),
                ("WARNING", "No asset with serial NOPE"),
                ("WARNING", "Several assets with serial DUP"),
            ],
        )
        self.assertEqual(SmartReport.objects.get(asset=self.sata).reallocated_sectors, 61)

    def test_fails_when_no_known_drive_reports(self) -> None:
        with FakeOpenObserve() as server, self.assertRaises(JobFailed):
            self._run(server)


ENV = {k: os.environ.get(f"NETBOX_SMART_TEST_OPENOBSERVE_{k}", "") for k in ("URL", "USERNAME", "PASSWORD")}


@unittest.skipUnless(all(ENV.values()), "needs a throwaway OpenObserve (NETBOX_SMART_TEST_OPENOBSERVE_*)")
class OpenObserveEndToEndTest(_Assets):
    """Ingest SMART series into a real OpenObserve, then run the job: the readings land in NetBox."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        now_ms = int(time.time() * 1000)
        captured = int(T1.timestamp())
        rows = [
            {
                "__name__": "smart_metric",
                "__type__": "gauge",
                "host": "backup",
                "serial": "YVKTVUGK",
                "field": "grown_defects",
                "_timestamp": now_ms,
                "value": 30,
            },
            {
                "__name__": "smart_metric",
                "__type__": "gauge",
                "host": "backup",
                "serial": "YVKTVUGK",
                "field": "non_medium_errors",
                "_timestamp": now_ms,
                "value": 7,
            },
            {
                "__name__": "smart_passed",
                "__type__": "gauge",
                "host": "backup",
                "serial": "YVKTVUGK",
                "_timestamp": now_ms,
                "value": 1,
            },
            {
                "__name__": "smart_captured_at_seconds",
                "__type__": "gauge",
                "host": "backup",
                "serial": "YVKTVUGK",
                "_timestamp": now_ms,
                "value": captured,
            },
        ]
        token = b64encode(f"{ENV['USERNAME']}:{ENV['PASSWORD']}".encode()).decode()
        req = Request(
            f"{ENV['URL'].rstrip('/')}/api/default/ingest/metrics/_json",
            data=json.dumps(rows).encode(),
            headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req, timeout=30) as resp:
            assert resp.status == 200, resp.status
        time.sleep(5)  # OpenObserve makes ingested rows queryable after its in-memory flush

    def test_job_syncs_from_openobserve(self) -> None:
        env = {f"NETBOX_SMART_OPENOBSERVE_{k}": v for k, v in ENV.items()}
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            job = SmartSyncJob.enqueue(immediate=True)
        finally:
            for k, v in old.items():
                os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)
        job = Job.objects.get(pk=job.pk)
        self.assertEqual(job.status, JobStatusChoices.STATUS_COMPLETED, job.log_entries)
        report = SmartReport.objects.get(asset=self.sas)
        self.assertEqual(
            (report.grown_defects, report.non_medium_errors, report.overall, report.captured_at),
            (30, 7, "PASSED", T1),
        )
        self.assertEqual(report.readings.count(), 1)
