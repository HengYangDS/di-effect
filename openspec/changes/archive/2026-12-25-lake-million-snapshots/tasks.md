# Tasks

## 1. Measurement

- [x] 1.1 Run the snapshot measurement to 1,000,000 snapshots. Done when
      `build/evidence/lake-million-snapshots/million.py` records commit latency, a fresh
      attach, a full scan, a point read, catalog size and data directory size at 100,000,
      250,000, 500,000, 750,000 and 1,000,000 snapshots in `million_results.json`, and the
      overall commit latency over the million commits.

## 2. The record

- [x] 2.1 Write DR-0069 in the record form. Done when
      `docs/decisions/dr-0069-lake-million-snapshots.md` carries `decision_id: DR-0069`,
      `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0069 under
      `relations.updated_by` and the passage DR-0069 adds ends with an "(Added to by DR-0069.)"
      mark with its link.
- [x] 2.3 Record DR-0069 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0069" and a DR-0069 row as Accepted on 2026-12-25.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
