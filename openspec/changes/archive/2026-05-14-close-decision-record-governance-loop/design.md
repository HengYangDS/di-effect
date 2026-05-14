# Design: Close Decision Record Governance Loop

---

## Context

ADR and DEC records are durable authority records. Their current checks validate steady-state
metadata, frontmatter, supersession, link registries, and generated indexes. The remaining gap is
transactional: authoring commands, changed-file guards, evidence semantics, and generated graph
surfaces need to agree on what a legitimate decision-record mutation is.

---

## Decisions

- `di-effect docs decision update` remains the only semantic-version authoring command. It now
  builds the next record text in memory, validates ledger invariants, plans derived artifacts
  against
  that future text, and writes all changed text files through temp-file replacement with rollback on
  write failure.
- Dry-run validates the requested primary-record transition and emits a unified diff. It does not
  write or refresh generated artifacts.
- `di-effect docs check quality decision-version-guard` compares changed ADR/DEC primary records
  against a Git base ref. It permits review-date-only refreshes, new `1.0` records, and a single
  command-shaped semantic update: frontmatter/body clocks advance together, one latest row is
  prepended, and historical rows are preserved unchanged.
- Ledger evidence parsing now returns typed references: `body-anchor`, `repo-path`,
  `repo-path-anchor`, `openspec-change`, `openspec-spec-scenario`, `test-proof`, and
  `registry-artifact`. The metadata checks and update command use the same parser and class rules.
- Authority deltas are checked by `Change Class` so rows describe a ruling, boundary, clarification,
  enforcement, generated surface, or authority transfer rather than generic activity.
- `di-effect docs decision create` creates initial ADR/DEC primary records with canonical
  frontmatter, initial `1.0` ledger rows, and optional generated-artifact refresh.
- `decision-artifacts` now owns the generated cross-family graph in
  `docs/_generated/decision-graph.md` and enforces that README files remain landing guides while
  generated record tables stay in index/map/link/graph artifacts.

---

## Risks / Trade-offs

- The diff guard cannot prove which editor produced a valid diff shape. It enforces the semantic
  transaction contract that the update command emits, which is the enforceable repository boundary.
- The generated graph can be wide because implementation and evidence references are explicit. That
  is acceptable for a derived audit artifact; primary READMEs stay concise.
- Historical Mechanized rows may use specific body anchors when code/spec proof was not preserved in
  the original record. New rows should prefer code, spec, proof, registry, or generated-artifact
  evidence.

---

## Migration Plan

- Add runtime and tests for update transaction planning, create, version guard, typed evidence, and
  generated graph materialization.
- Refresh ADR/DEC operating guidance, templates, and generated docs.
- Run focused tests and decision quality checks.
- Archive this change into the live document-lifecycle spec after validation.

---

## Open Questions

- None.
