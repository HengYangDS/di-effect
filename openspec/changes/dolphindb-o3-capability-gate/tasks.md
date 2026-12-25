# Tasks

## 1. Measurement

- [x] 1.1 Run the DolphinDB O3 probe against DolphinDB 3.00.6 on loopback with audit logging
      enabled. Done when `build/evidence/dolphindb-o3-gates/probe_ddb.py` records, in
      `probe_ddb_results.json`, the ticket scope and expiry, the missing access-token function,
      the audit logs and the forged-row result, and the missing Parquet plugin.
- [x] 1.2 Run the structured-audit probe. Done when `probe_ddb_structured.py` records, in
      `probe_ddb_structured_results.json`, the binary audit files and the result of appending
      and flipping bytes.
- [x] 1.3 Run the DuckLake on Postgres probe. Done when `probe_lake.py` records, in
      `probe_lake_results.json`, the VALID UNTIL role before and after expiry, the
      catalog-wide scope, the missing audit extension, the snapshot-history edit, and the
      concurrent writer results.

## 2. The record

- [x] 2.1 Write DR-0076 in the record form. Done when
      `docs/decisions/dr-0076-dolphindb-o3-capability-gate.md` carries `decision_id: DR-0076`,
      `decision_status: accepted`, `date: 2026-12-26`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0076 under
      `relations.updated_by`, marks the O3 sentence answered with a link to DR-0076, and the
      passage DR-0076 adds ends with an "(Added to by DR-0076.)" mark with its link.
- [x] 2.3 Record DR-0076 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0076" and a DR-0076 row as Accepted on 2026-12-26.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
