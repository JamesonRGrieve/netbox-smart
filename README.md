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

NetBox is the source of truth for the *last-known* snapshot; a monitoring reconciler pushes fresh
readings. Deleting the Asset deletes its report (`CASCADE`) — the snapshot only describes the drive.

`SmartReport` inherits `NetBoxModel` (custom fields, tags, change logging, GraphQL, REST API).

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
