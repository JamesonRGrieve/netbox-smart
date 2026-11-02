<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# netbox-smart

A NetBox 4.6 plugin: a **native source of truth for drive SMART health snapshots**. It makes the
`smart_*` data that the prod-lab previously kept in `netbox_inventory.Asset` custom fields into a
first-class model. Depends only on **`netbox-inventory`**.

## Model

- **SmartReport** — 1:1 with a `netbox_inventory.Asset`, holding the latest SMART snapshot
  (overwrite-in-place + `captured_at`, matching `drive-smart-to-netbox.py`'s semantics):
  `overall` (PASSED/FAILING/UNKNOWN), `temperature_c`, `power_on_hours`, `power_cycles`,
  `reallocated_sectors`, `pending_sectors`, `uncorrectable`, `crc_errors`, `wear_percent`,
  `total_tb_written`, `last_self_test`, `captured_at`, and for SAS drives `grown_defects` and
  `non_medium_errors`.

- **SmartReading** — every reading of a drive, keyed on (`asset`, `captured_at`), with the same
  fields. Saving a `SmartReport` that has a `captured_at` records that reading too: a new capture
  time adds a reading, the same capture time overwrites it. Older readings can be imported directly
  (`POST /api/plugins/smart/readings/`). A report's page shows its latest 25 readings and links to
  the full list (`/plugins/smart/readings/?asset_id=<id>`).

## Daily sync from OpenObserve

The hypervisors' collector (tofu-providers `modules/services/hv_alloy`) runs smartctl hourly and
ships these series to OpenObserve through Alloy, one set per drive, labelled by `serial`:
`smart_metric{field="<SmartReport field>"}`, `smart_passed` (1/0) and `smart_captured_at_seconds`.

The **SMART sync from OpenObserve** system job (daily, on the rq worker) reads the current value of
each series over OpenObserve's PromQL API and writes each drive's reading to the SmartReport of the
Asset with that serial (creating the report if needed), which adds the day's reading to its
history. A drive whose capture time hasn't moved is left alone; a serial with no Asset, or with
several, is logged as a warning and never guessed. Fields the collector doesn't report (e.g.
`last_self_test`) keep their value.

Configure it in the NetBox services' environment (never in `configuration.py`):

| Variable | |
|---|---|
| `NETBOX_SMART_OPENOBSERVE_URL` | e.g. `http://openobserve.example` |
| `NETBOX_SMART_OPENOBSERVE_ORGANIZATION` | default `default` |
| `NETBOX_SMART_OPENOBSERVE_USERNAME`, `NETBOX_SMART_OPENOBSERVE_PASSWORD` | the sync's OpenObserve account |

Unset, the job logs "Not configured" and does nothing. Anything that writes a report directly keeps
working; the history builds itself either way. Trend a counter with
the readings API, e.g. `?asset_id=<id>&ordering=captured_at` or `?reallocated_sectors__gt=0`.
Migration `0002` seeds each drive's history with its current report. Deleting the Asset deletes its
report and readings (`CASCADE`); deleting only the report keeps the history.

Both models inherit `NetBoxModel` (custom fields, tags, change logging, REST API). Readings written
with `bulk_create` or `QuerySet.update()` on reports bypass `save()` and are not recorded.

## Migrating from the legacy custom fields

```bash
python manage.py backfill_smart_from_inventory --dry-run        # report only
python manage.py backfill_smart_from_inventory                  # upsert SmartReport per asset
python manage.py backfill_smart_from_inventory --deprecate-fields  # then delete the 12 smart_* CustomFields
```

The backfill is idempotent (upsert keyed on the asset). Hardware-identity custom fields
(`drive_model`, `drive_firmware`, `drive_media`, `drive_capacity_gb`) are left untouched.

## Install

`netbox-inventory` must be installed first.

```bash
uv pip install --python /opt/netbox/venv/bin/python -e .   # or: pip install netbox-smart
# add "netbox_smart" to PLUGINS in configuration.py
python manage.py migrate netbox_smart
python manage.py collectstatic --no-input
systemctl restart netbox netbox-rq
```

## Develop / test

```bash
python /opt/netbox/app/netbox/manage.py test netbox_smart --keepdb -v2
# the end-to-end sync test needs a throwaway OpenObserve (it ingests its own series):
#   NETBOX_SMART_TEST_OPENOBSERVE_URL / _USERNAME / _PASSWORD
python /opt/netbox/app/netbox/manage.py makemigrations netbox_smart --check --dry-run
```

## License

AGPL-3.0-or-later.
