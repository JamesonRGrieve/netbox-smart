# SPDX-License-Identifier: AGPL-3.0-or-later
"""The daily OpenObserve -> NetBox SMART sync, as a NetBox system job (run by the rq worker)."""

from typing import Any

from core.choices import JobIntervalChoices
from core.exceptions import JobFailed
from netbox.jobs import JobRunner, system_job

from . import sync


@system_job(interval=JobIntervalChoices.INTERVAL_DAILY)
class SmartSyncJob(JobRunner):
    class Meta:
        name = "SMART sync from OpenObserve"

    def run(self, *args: Any, **kwargs: Any) -> None:
        config = sync.OpenObserveConfig.from_env()
        if config is None:
            self.logger.info(f"Not configured: set {sync.ENV_PREFIX}URL, _USERNAME and _PASSWORD.")
            return
        result = sync.apply(sync.parse(sync.fetch(config)))
        self.logger.info(
            f"created {len(result.created)}, updated {len(result.updated)}, unchanged {len(result.unchanged)}"
        )
        for label, serials in (
            ("No asset with serial", result.unmatched),
            ("Several assets with serial", result.ambiguous),
        ):
            for serial in serials:
                self.logger.warning(f"{label} {serial}")
        if not (result.created or result.updated or result.unchanged):
            raise JobFailed("OpenObserve returned no SMART readings for any known drive.")
