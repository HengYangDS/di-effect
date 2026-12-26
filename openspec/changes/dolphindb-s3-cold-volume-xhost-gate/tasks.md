# Tasks

## 1. Measurement

- [x] 1.1 Run the DolphinDB S3 cold-volume probe against moto 5.1.18 on host loopback. Done
      when `build/evidence/dolphindb-s3-cold-volume-xhost/xhost_loopback_moto.json` records the
      round trip, the migration tasks and bucket objects, the chunk permissions, the refusals
      and the hot and cold latency before and after the migration.
- [x] 1.2 Run the same probe against moto 5.1.18 in the Parallels macOS guest across the VM
      bridge. Done when `xhost_guest_moto.json` records the same fields for the guest endpoint
      and the data node log reads that endpoint.

## 2. The record

- [x] 2.1 Write DR-0084 in the record form. Done when the DR-0084 file carries decision id
      DR-0084, status accepted, date 2026-12-26, updates DR-0060, and the five sections in
      order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0084 under
      `relations.updated_by` and the passage DR-0084 adds ends with an "(Added to by DR-0084.)"
      mark with its link.
- [x] 2.3 Record DR-0084 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0084" and a DR-0084 row as Accepted on
      2026-12-26.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
