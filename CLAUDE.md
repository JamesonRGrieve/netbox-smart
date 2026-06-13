# netbox-smart — Agent Operating Guide

Same engineering + test discipline as `../netbox-pf`, `../netbox-fs`, `../netbox-zfs`.

`netbox-smart` is an **AGPL-3.0** NetBox 4.6 plugin: the **native source of truth for drive SMART
health snapshots**. It models the `smart_*` data as a first-class `SmartReport` (1:1 with a
`netbox_inventory.Asset`) instead of Asset custom fields. It **depends only on `netbox-inventory`**
and is independent of `netbox-fs`/`netbox-zfs`.

---

## Key Directives / Rules

### DO, ALWAYS:
- Required-for-function parameters are **required positional**.
- Any source change gets **comprehensive tests WITHOUT MOCKS** under `netbox_smart/tests/`.
- Concise code; **SPDX header on every source file**.

### DO NOT, EVER:
- Make assumptions or answer with "is likely" / "probably".
- Skip a failing test instead of fixing the root cause.
- **Mock the database, the ORM, the NetBox API test client, or any integration path.** Real test
  DB only. The backfill command is tested against real Asset fixtures with `custom_field_data`.

### Python / Django Guidelines:
- Import children of `datetime`: `from datetime import datetime`.
- Imports are package-relative inside `netbox_smart` (`from .models import SmartReport`).
- Models inherit `netbox.models.NetBoxModel`.
- Migrations are **hand-authored**; verify with `makemigrations netbox_smart --check --dry-run`.

---

## Architecture (NetBox 4.6 plugin)

| File | Responsibility |
|------|----------------|
| `__init__.py` | `PluginConfig` — name `netbox_smart`, `base_url='smart'` |
| `choices.py` | `SmartOverallChoices` (PASSED/FAILING/UNKNOWN) |
| `models.py` | `SmartReport` — 1:1 → `netbox_inventory.Asset` (CASCADE), the 12 `smart_*` fields + `captured_at` |
| `migrations/` | hand-authored; FK to `netbox_inventory.Asset` |
| `api/`, `filtersets.py`, `tables.py`, `forms.py`, `views.py`, `urls.py`, `navigation.py`, `templates/` | REST API + UI |
| `management/commands/backfill_smart_from_inventory.py` | idempotent upsert from legacy `smart_*` custom fields; `--dry-run`, `--deprecate-fields` |

### Model notes
- Latest-snapshot, overwrite-in-place (one `SmartReport` per asset). Not a time series — NetBox
  holds the last-known reading; trend history belongs in monitoring.
- `CASCADE` on the asset FK (the report only describes the drive; no downstream dependents).

---

## Testing (NO MOCKS — real DB, NetBox test framework)
- `python /opt/netbox/app/netbox/manage.py test netbox_smart --keepdb -v2`.
- Coverage bar: model, serializer, filterset, view, and the backfill command (upsert idempotency,
  `--dry-run` writes nothing, `--deprecate-fields` removes the CustomField rows, captured_at parse).

---

## Licensing
- **AGPL-3.0-or-later**. SPDX header in every file.
