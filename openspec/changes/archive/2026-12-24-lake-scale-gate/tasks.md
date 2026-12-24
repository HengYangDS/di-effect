# Tasks

## 1. Measurement

- [x] 1.1 Measure commit latency to 10,000 tables. Done when
      `build/evidence/lake-scale-gate/scale.py` records commit latency at 1,000, 5,000 and
      10,000 tables and the catalog size at each point in `scale_results.json`.
- [x] 1.2 Measure commit latency and reads to 50,000 snapshots. Done when `scale_results.json`
      records commit latency, a fresh attach, a full scan and a point read at 2,000, 5,000,
      10,000, 25,000 and 50,000 snapshots with the catalog size and data-file count.

## 2. The record

- [x] 2.1 Write DR-0068 in the record form. Done when
      `docs/decisions/dr-0068-lake-scale-gate.md` carries `decision_id: DR-0068`,
      `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0068 under
      `relations.updated_by` and the passage DR-0068 adds ends with an "(Added to by DR-0068.)"
      mark with its link.
- [x] 2.3 Record DR-0068 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0068" and a DR-0068 row as Accepted on 2026-12-25.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
