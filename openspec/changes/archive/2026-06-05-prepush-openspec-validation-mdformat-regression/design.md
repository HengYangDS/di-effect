# Design: Pre-push OpenSpec Validation Mdformat Regression

---

## Context

The failed full policy gate named one live OpenSpec spec file as not formatted. The live
`document-lifecycle` spec already owns the rule: live OpenSpec spec formatting drift reported by
docs or policy jobs must be repaired through `di-effect docs format markdown`.

## Decision

Use the repository formatter wrapper on the reported file and archive this repair with
`--skip-specs`, because the live formatter semantics already exist and should not be duplicated.

## Alternatives Rejected

- Raw `mdformat`: rejected because the repository wrapper is the formatter authority.
- Hand-wrapping the line: rejected because it bypasses the exact gate that failed.
- Adding another live requirement: rejected because `document-lifecycle` already covers this case.
