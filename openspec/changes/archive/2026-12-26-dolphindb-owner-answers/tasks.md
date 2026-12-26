# Tasks

## 1. The record

- [x] 1.1 Write DR-0082 in the record form. Done when the file carries decision id DR-0082,
      status accepted, date 2026-12-26, the five sections in order, and each owner answer
      with the deferred resource item marked as available and deferred to later.
- [x] 1.2 Mark DR-0060, DR-0059, DR-0064, DR-0078, DR-0080 and DR-0081 as updated in part.
      Done when each carries DR-0082 under `relations.updated_by` and a passage ending with
      "(Added to by DR-0082.)" with its link.
- [x] 1.3 Record DR-0082 in the decision index. Done when `docs/decisions/README.md` lists the
      DR-0082 row and shows the updated rows as "Accepted, updated by DR-0082".

## 2. The checks

- [x] 2.1 Run OpenSpec validation and the documentation checks. Done when
      `openspec validate --all --strict --json` passes with `skip_specs: true` and the
      repository's documentation checks pass on the changed files.
