# Tasks

## 1. The record

- [x] 1.1 Accept the committee's O1 ruling as the basis of the record. Done when DR-0059 records
      the owner's acceptance of the migration to the open-format lake and the committee's
      consensus by role and date.
- [x] 1.2 Write DR-0059 in the beta.16 record form. Done when
      `docs/decisions/dr-0059-dolphindb-ducklake-fusion.md` carries `decision_id: DR-0059`,
      `decision_status: accepted`, `date: 2026-12-18`, a `relations.current_owner` list naming
      the four specifications, and the sections Context; Decision; Alternatives Rejected;
      Consequences and Boundary; Evidence and Revisit in that order, with no code block, task
      checkbox or embedded HTML.
- [x] 1.3 Record DR-0059 in the decision index. Done when `docs/decisions/README.md` carries its
      row with the record's title, status Accepted and date 2026-12-18.
- [x] 1.4 Write the Change's design. Done when `design.md` carries the architecture with one
      semantic owner per behaviour, the decision register with reasoning and trade-offs, the
      Candidate routes and their gates, the owner questions O2–O8, the unverified items and
      proof gates, the Change sequence and the spec delta list.

## 2. The checks

- [x] 2.1 Run the repository checks and OpenSpec validation. Done when
      `openspec validate --all --strict --json`, `ethos lane format --check`, and the
      repository's documentation and relevant unit checks pass.
