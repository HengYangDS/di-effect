# Tasks

## 1. Measurement

- [x] 1.1 Run the DolphinDB S3 cold-volume probe on MinIO over loopback. Done when
      `build/evidence/dolphindb-s3-cold-volume/s3_cold_probe.py` records, in
      `s3_cold_results.json`, the plugin install, the migration tasks and bucket objects, the
      chunk permissions, the read-only refusals, the hot-versus-cold latency, the warm-back
      attempts and the `dropPartition` result.
- [x] 1.2 Observe the automatic hourly check on `dfs://s3auto`. Done when
      `build/evidence/dolphindb-s3-cold-volume/auto_poll.out` records whether the automatic
      check migrated the database and when.

## 2. The record

- [x] 2.1 Write DR-0081 in the record form. Done when the DR-0081 file carries decision id
      DR-0081, status accepted, date 2026-12-26, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0081 under
      `relations.updated_by` and the passage DR-0081 adds ends with an "(Added to by DR-0081.)"
      mark with its link.
- [x] 2.3 Record DR-0081 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0081" and a DR-0081 row as Accepted on
      2026-12-26.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
