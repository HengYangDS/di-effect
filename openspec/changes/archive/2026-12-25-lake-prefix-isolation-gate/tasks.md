# Tasks

## 1. Measurement

- [x] 1.1 Run the prefix isolation probe. Done when
      `build/evidence/lake-prefix-isolation/probe.py` records, in `probe_results.json`, the
      prefix-scoped read and write, the cross-prefix refusals, the catalog attach and
      statistics count across prefixes, the read-only credential, the credential without bucket
      listing, and the catalog data path and object layout.

## 2. The record

- [x] 2.1 Write DR-0070 in the record form. Done when
      `docs/decisions/dr-0070-lake-prefix-isolation-gate.md` carries `decision_id: DR-0070`,
      `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the
      five sections in order, with no code block, task checkbox or embedded HTML.
- [x] 2.2 Mark DR-0060 as updated in part. Done when it carries DR-0070 under
      `relations.updated_by` and the passage DR-0070 adds ends with an "(Added to by DR-0070.)"
      mark with its link.
- [x] 2.3 Record DR-0070 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0060 row as "Accepted, updated by DR-0070" and a DR-0070 row as Accepted on 2026-12-25.

## 3. The checks

- [x] 3.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true`, and
      `ethos lane format --check` and the repository's documentation checks pass on the changed
      files.
