# Tasks

## 1. Measurement

- [x] 1.1 Run the DolphinDB automatic tiered-storage check probe. Done when
      `build/evidence/dolphindb-cold-volume/probe_auto.py` records, in
      `probe_auto_results.json` and `probe_auto.out`, the policy set time and the chunk
      permissions, row counts, recovery tasks and cold-volume size polled for 80 minutes.

## 2. The record

- [x] 2.1 Write DR-0083 in the record form. Done when the DR-0083 file carries decision id
      DR-0083, status accepted, date 2026-12-26, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0083 under
      `relations.updated_by` and the passage DR-0083 adds ends with an "(Added to by DR-0083.)"
      mark with its link.
- [x] 2.3 Record DR-0083 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0083" and a DR-0083 row as Accepted on
      2026-12-26.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
