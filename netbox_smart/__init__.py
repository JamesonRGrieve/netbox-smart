# SPDX-License-Identifier: AGPL-3.0-or-later
"""netbox-smart: a native NetBox source of truth for drive SMART health.

Makes the SMART telemetry that previously lived in ``netbox_inventory.Asset`` custom fields into a
first-class ``SmartReport`` (1:1 with an Asset, the latest reading) and keeps every reading as a
``SmartReading`` (the drive's history). Depends only on ``netbox-inventory``; independent of the
netbox-fs / netbox-zfs storage stack.
"""
from netbox.plugins import PluginConfig

__version__ = "0.1.0"


class NetBoxSmartConfig(PluginConfig):
    name = "netbox_smart"
    verbose_name = "SMART Health"
    description = "Native SoT for drive SMART health snapshots and history"
    version = __version__
    author = "Jameson"
    base_url = "smart"
    min_version = "4.6.0"
    max_version = "4.6.99"


config = NetBoxSmartConfig
