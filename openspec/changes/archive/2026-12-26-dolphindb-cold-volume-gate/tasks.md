# Tasks

## 1. Measurement

- [x] 1.1 Run the DolphinDB cold-volume probe. Done when
      `build/evidence/dolphindb-cold-volume/probe_cold.py` records, in
      `probe_cold_results.json`, the policy refusals and acceptance, the migration band moved,
      the read-only refusals, the row counts, and the hot-versus-cold latency both before and
      after migration.

## 2. The record

- [x] 2.1 Write DR-0079 in the record form. Done when the DR-0079 file carries decision id
      DR-0079, status accepted, date 2026-12-26, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0079 under
      `relations.updated_by` and the passage DR-0079 adds ends with an "(Added to by DR-0079.)"
      mark with its link.
- [x] 2.3 Record DR-0079 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0079" and a DR-0079 row as Accepted on
      2026-12-26.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
