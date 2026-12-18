# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for SmartSyncJob (no mocks — exercises real env-var guard path)."""

from __future__ import annotations

import logging
import os
from importlib import import_module
from typing import Any

from netbox_smart import sync
from netbox_smart.jobs import SmartSyncJob

_django_test: Any = import_module("django.test")
_SimpleTestCase: Any = _django_test.SimpleTestCase


class SmartSyncJobTest(_SimpleTestCase):
    def test_run_returns_cleanly_when_unconfigured(self) -> None:
        keys = (f"{sync.ENV_PREFIX}URL", f"{sync.ENV_PREFIX}USERNAME", f"{sync.ENV_PREFIX}PASSWORD")
        saved = {k: os.environ.pop(k, None) for k in keys}
        try:
            job: Any = object.__new__(SmartSyncJob)
            job.logger = logging.getLogger("netbox_smart.tests.jobs")
            self.assertIsNone(job.run())
        finally:
            for k, v in saved.items():
                if v is not None:
                    os.environ[k] = v
