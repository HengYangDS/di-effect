# Tasks

## 1. Measurement

- [x] 1.1 Run the authorization probe against DolphinDB 3.00.6 on loopback. Done when
      `build/evidence/dolphindb-row-column-grants/probe.py` records, in `probe_results.json`,
      the table-read scope, the sensitive-column masking and column-scoped sensitive view, the
      function-view row filter, the group grant and the refused purpose token.

## 2. The record

- [x] 2.1 Write DR-0075 in the record form. Done when
      `docs/decisions/dr-0075-dolphindb-row-column-grants-gate.md` carries `decision_id: DR-0075`,
      `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0075 under
      `relations.updated_by` and the passage DR-0075 adds ends with an "(Added to by DR-0075.)"
      mark with its link.
- [x] 2.3 Record DR-0075 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0075" and a DR-0075 row as Accepted on 2026-12-25.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
