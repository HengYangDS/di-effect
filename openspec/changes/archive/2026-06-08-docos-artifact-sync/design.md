# Design: DocOS Artifact Sync

---

## Context

The generated quality tooling inventory size changed, and DocOS artifacts carry that size in the
catalog and fact ledger. Full policy correctly failed until those generated projections matched the
current tracked files.

## Decision

Use `di-effect docs artifacts control` as the generator and keep the change limited to the generated
JSON artifacts. The live document-lifecycle spec already requires generated catalog and fact-ledger
projections to stay synchronized, so archive with `--skip-specs` after validation.

## Alternatives Rejected

- Hand-edit the JSON values: rejected because DocOS artifacts are generated.
- Change the full policy gate: rejected because it correctly caught generated projection drift.
- Add another live document-lifecycle scenario: rejected because the existing generated artifact
  synchronization contract already covers this repair.
