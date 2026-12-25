# Tasks

## 1. Measurement

- [x] 1.1 Run the catalog grant boundary probe. Done when
      `build/evidence/lake-grant-boundary/probe.py` records, in `probe_results.json`, the reader
      baseline, the column-privilege refusals on the data-file and statistics tables, the
      partition-level row filter through row-level security and a filtered view, the statistics
      visible under that filter, the writer insert through the view and the reader's refused
      write.

## 2. The record

- [x] 2.1 Write DR-0074 in the record form. Done when
      `docs/decisions/dr-0074-lake-catalog-grant-boundary.md` carries the decision id DR-0074,
      `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0074 under
      `relations.updated_by` and the passage DR-0074 adds ends with an "(Added to by DR-0074.)"
      mark with its link.
- [x] 2.3 Record DR-0074 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0074" and a DR-0074 row as Accepted on 2026-12-25.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
