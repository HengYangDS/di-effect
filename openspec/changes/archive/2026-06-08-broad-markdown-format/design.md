# Design: Broad Markdown Format Repair

---

## Boundary

This change is a formatter repair only. It does not alter document ownership, command semantics,
examples catalog generation, or tool contracts.

## Approach

- Use the repository formatter wrapper, `di-effect docs format markdown`, on the exact files
  reported by policy.
- Keep the OpenSpec delta on `document-lifecycle`, because the existing capability already owns
  governed Markdown formatter behavior.
- Archive with `--skip-specs` after validation, because the live specification already contains the
  formatter authority requirement and this change only records an additional repair scenario.

## Validation

The proof sequence is changed-scope first: markdown check, DocOS artifact check, diff whitespace
check, scoped policy, OpenSpec gates, archive, range policy, and local task closeout.
