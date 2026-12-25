# Tasks

## 1. Measurement

- [x] 1.1 Run the Arrow pull at both positions. Done when
      `build/evidence/lake-arrow-beyond-loopback/pull.py` records, in `host_loopback.json`,
      `host_loopback_2.json`, `guest_bridge.json` and `guest_bridge_2.json`, the connection
      time, the DECIMAL and DOUBLE partition pulls, the three-column pull, the fidelity values
      and the peak memory for the host over loopback and the guest across the VM bridge.

## 2. The record

- [x] 2.1 Write DR-0072 in the record form. Done when
      `docs/decisions/dr-0072-lake-arrow-beyond-loopback-gate.md` carries
      `decision_id: DR-0072`, `decision_status: accepted`, `date: 2026-12-25`,
      `relations.updates: DR-0060`, and the five sections in order, with no code
      block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0072 under
      `relations.updated_by` and the passage DR-0072 adds ends with an "(Added to by DR-0072.)"
      mark with its link.
- [x] 2.3 Record DR-0072 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0072" and a DR-0072 row as Accepted on 2026-12-25.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
