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
| `models.py` | abstract `SmartMetrics` (the 11 metric fields); `SmartReport` — 1:1 → `netbox_inventory.Asset` (CASCADE), latest reading + `captured_at`; `SmartReading` — FK → Asset (CASCADE), one per (`asset`, `captured_at`) |
| `migrations/` | hand-authored; FK to `netbox_inventory.Asset` |
| `api/`, `filtersets.py`, `tables.py`, `forms.py`, `views.py`, `urls.py`, `navigation.py`, `templates/` | REST API + UI |
| `sync.py`, `jobs.py` | OpenObserve PromQL -> SmartReport by serial (`fetch`/`parse`/`apply`); `SmartSyncJob`, a daily `@system_job` registered in `ready()`; config from `NETBOX_SMART_OPENOBSERVE_*` env |
| `management/commands/backfill_smart_from_inventory.py` | idempotent upsert from legacy `smart_*` custom fields; `--dry-run`, `--deprecate-fields` |

### Model notes
- `SmartReport` is the latest snapshot, overwrite-in-place (one per asset). `SmartReport.save()`
  records it as a `SmartReading` when `captured_at` is set (update_or_create on asset + captured_at),
  so the history is the series of every capture written. `bulk_create`/`update()` bypass it.
- Migration `0002` seeds one reading per existing report with a `captured_at`.
- `CASCADE` on the asset FK (the report only describes the drive; no downstream dependents).

---

## Testing (NO MOCKS — real DB, NetBox test framework)
- `python /opt/netbox/app/netbox/manage.py test netbox_smart --keepdb -v2`.
- Coverage bar: model (incl. history recording), serializer, filterset, view, the 0002 seed, the sync (`parse`/`apply` on the real DB; the job end to end against a real throwaway OpenObserve via `NETBOX_SMART_TEST_OPENOBSERVE_*`), and the backfill command (upsert idempotency,
  `--dry-run` writes nothing, `--deprecate-fields` removes the CustomField rows, captured_at parse).

---

## Licensing
- **AGPL-3.0-or-later**. SPDX header in every file.

## Gate and ratchets

Never run lint, type checks or tests on the desktop. The gate runs on a build runner under a Chief of Staff GO, on an
ephemeral NetBox at prod's release with every SI 186 plugin loaded (SOP *Testing a NetBox Plugin on a Build Runner*),
in two tiers; the slow tier runs only once the fast tier is green at that SHA.

- **Fast:** `tools/test_ratchet.py`, `ruff format --check` (zero diff, hard), then the measured metrics: `ruff check`,
  `basedpyright --strict` (app and tests counted apart), `--verifytypes` (needs `netbox_smart/py.typed`), `vulture
  --min-confidence 80` and `tools/ratchet.py scan`; then `tools/ratchet.py check fast`.
- **Slow:** `makemigrations netbox_smart --check --dry-run`, the suite under coverage (`[tool.coverage]` in
  `pyproject.toml`), then `tools/ratchet.py check slow` and `final`.

`.ratchet-baseline.json` holds every metric; a metric may improve and never regress. The gate never writes the
baseline: a seed or an improvement fails the run with the whole baseline printed between `RATCHET_BASELINE_BEGIN` and
`RATCHET_BASELINE_END`, and that block is committed as the new baseline. `tools/ratchet.py` and `tools/test_ratchet.py`
are byte-identical copies of netbox-host's reference (checked by md5); change them there first.
