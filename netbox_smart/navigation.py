# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.plugins import PluginMenu, PluginMenuButton, PluginMenuItem

from .menuperms import guarded

_reports = PluginMenuItem(
    link="plugins:netbox_smart:smartreport_list",
    link_text="SMART Reports",
    buttons=[PluginMenuButton("plugins:netbox_smart:smartreport_add", "Add", "mdi mdi-plus-thick")],
)

_readings = PluginMenuItem(
    link="plugins:netbox_smart:smartreading_list",
    link_text="SMART Readings",
    buttons=[PluginMenuButton("plugins:netbox_smart:smartreading_add", "Add", "mdi mdi-plus-thick")],
)

menu: PluginMenu = PluginMenu(
    label="SMART Health",
    groups=(("SMART", (_reports, _readings)),),
    icon_class="mdi mdi-heart-pulse",
)
menu = guarded(menu)
