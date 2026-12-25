# Tasks

## 1. Measurement

- [x] 1.1 Run the cross-host latency probe. Done when
      `build/evidence/lake-cross-host-latency/probe.py` records, in `probe_results.json`, the
      raw round trip, the commit latency, the 5,000,000-row write and read, the fresh attach
      and the point partition read for loopback MinIO, loopback moto and the guest moto with
      101 objects per prefix.

## 2. The record

- [x] 2.1 Write DR-0071 in the record form. Done when
      `docs/decisions/dr-0071-lake-cross-host-latency-gate.md` carries `decision_id: DR-0071`,
      `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0071 under
      `relations.updated_by` and the passage DR-0071 adds ends with an "(Added to by DR-0071.)"
      mark with its link.
- [x] 2.3 Record DR-0071 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0071" and a DR-0071 row as Accepted on 2026-12-25.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
