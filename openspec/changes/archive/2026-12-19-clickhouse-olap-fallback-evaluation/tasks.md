# Tasks

## 1. The record

- [x] 1.1 Write DR-0061 in the record form. Done when
      `docs/decisions/dr-0061-clickhouse-olap-fallback.md` carries `decision_id: DR-0061`,
      `decision_status: accepted`, `date: 2026-12-19`, `relations.updates: DR-0060`, and the five
      sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
      Revisit in that order, with no code block, task checkbox or embedded HTML.
- [x] 1.2 Mark DR-0060 as updated in part. Done when it carries `updated_by: DR-0061` under
      `relations` and the ClickHouse bullet in Alternatives Rejected ends with a
      "(Replaced by DR-0061.)" mark with its link.
- [x] 1.3 Record DR-0061 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0061" and a DR-0061 row as Accepted on 2026-12-19.
- [x] 1.4 Update the research note sentence. Done when `docs/research/dolphindb-evaluation.md`
      names DR-0061 and says open question 3 is answered for the OLAP layer only.

## 2. The checks

- [x] 2.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
