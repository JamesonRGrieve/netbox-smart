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
  `total_tb_written`, `last_self_test`, `captured_at`.

- **SmartReading** — every reading of a drive, keyed on (`asset`, `captured_at`), with the same
  fields. Saving a `SmartReport` that has a `captured_at` records that reading too: a new capture
  time adds a reading, the same capture time overwrites it. Older readings can be imported directly
  (`POST /api/plugins/smart/readings/`). A report's page shows its latest 25 readings and links to
  the full list (`/plugins/smart/readings/?asset_id=<id>`).

The reconciler keeps writing the report as before; the history builds itself. Trend a counter with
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
python /opt/netbox/app/netbox/manage.py makemigrations netbox_smart --check --dry-run
```

## License

AGPL-3.0-or-later.
