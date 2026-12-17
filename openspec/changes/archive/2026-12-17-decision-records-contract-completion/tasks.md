# Tasks

## 1. Restore the removed records

- [x] 1.1 Restore the 13 removed records as superseded DR files with the contract front matter,
      title, banner and old sections. Done when each file passes `decision_record_gaps` and names
      its `formerly`, `restored_from`, `superseded_by` and `current_owner`.
- [x] 1.2 Set the reverse `supersedes` relation on DR-0018, DR-0049 and the restored DR-0043,
      DR-0045 and DR-0046. Done when each successor names every record it replaced.

## 2. Rewrite the index

- [x] 2.1 Rewrite `docs/decisions/README.md` to the contract's index form. Done when it holds a
      `Purpose:` sentence, a `See also:` pointer, one three-column table with 58 rows and the
      contract's legend line, and no rule text.

## 3. The checks

- [x] 3.1 Run `ethos lane format --check` on the changed files, `openspec validate --strict` and
      the engine's docs health report. Done when all pass with no gap.
