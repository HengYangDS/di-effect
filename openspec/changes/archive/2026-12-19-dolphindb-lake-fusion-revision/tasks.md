# Tasks

## 1. The record

- [x] 1.1 Write DR-0060 in the record form. Done when
      `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md` carries `decision_id: DR-0060`,
      `decision_status: accepted`, `date: 2026-12-19`, `relations.updates: DR-0059`, and the five
      sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
      Revisit in that order, with no code block, task checkbox or embedded HTML.
- [x] 1.2 Mark DR-0059 as updated in part. Done when it carries `updated_by: DR-0060` under
      `relations` and each of the four replaced sentences or list items ends with a
      "(Replaced by [DR-0060](../../../../docs/decisions/dr-0060-dolphindb-primary-lakehouse.md).)"
      mark.
- [x] 1.3 Record DR-0060 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0059 row as "Accepted, updated by DR-0060" and a DR-0060 row as Accepted on 2026-12-19.
- [x] 1.4 Write the Change's design. Done when `design.md` carries the architecture with one
      semantic owner per behaviour, the diff against DR-0059, the gates with measured results,
      the risks, the Change sequence, and cites `DR-0059` and `DR-0060`.

## 2. The checks

- [x] 2.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
