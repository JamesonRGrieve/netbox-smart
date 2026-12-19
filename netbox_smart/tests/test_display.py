# SPDX-License-Identifier: AGPL-3.0-or-later
"""How a report page shows values that are not set."""

from __future__ import annotations

from importlib import import_module
from typing import Any

_test: Any = import_module("django.test")
_TestCase: Any = _test.TestCase


def _viewer() -> Any:
    users: Any = import_module("users.models")
    return users.User.objects.create_superuser("page-viewer", "viewer@example.com", "pass")


class UnsetOverallTest(_TestCase):
    def test_unset_overall_shows_a_dash(self) -> None:
        self.client.force_login(_viewer())
        views: Any = import_module("netbox_smart.tests.test_views")
        models: Any = import_module("netbox_smart.models")
        report = models.SmartReport.objects.create(asset=views._assets("DASH-1")[0])
        page = " ".join(self.client.get(report.get_absolute_url()).content.decode().split())
        self.assertIn('<th scope="row">Overall</th><td><span class="text-muted">', page)
