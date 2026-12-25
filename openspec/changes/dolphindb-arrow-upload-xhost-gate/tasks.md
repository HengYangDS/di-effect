# Tasks

## 1. Measurement

- [x] 1.1 Run the upload probe at host loopback and in the guest across the bridge. Done when
      `build/evidence/dolphindb-arrow-upload-xhost/upload_probe.py` records, in
      `host_loopback_1.json` to `host_loopback_3.json` and `guest_bridge_1.json` to
      `guest_bridge_3.json`, the upload refusals, the exact conversions, the PKEY dedup and
      update, the stream append and the 1,000,000-row upload at both positions.

## 2. The record

- [x] 2.1 Write DR-0073 in the record form. Done when
      `docs/decisions/dr-0073-dolphindb-arrow-upload-xhost-gate.md` carries `decision_id: DR-0073`,
      `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0073 under
      `relations.updated_by` and the passage DR-0073 adds ends with an "(Added to by DR-0073.)"
      mark with its link.
- [x] 2.3 Record DR-0073 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0073" and a DR-0073 row as Accepted on 2026-12-25.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
