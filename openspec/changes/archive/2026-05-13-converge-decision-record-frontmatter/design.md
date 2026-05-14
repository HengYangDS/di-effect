# Design: Converge Decision Record Frontmatter

---

## Context

ADR and DEC records now share indexes, dependency maps, decision ledgers, code-link registries, and
a guarded semantic update command. Frontmatter is the remaining authority leak: ADR and DEC examples
mostly use the same shape, but the live operating model still permits ADR-specific legacy
frontmatter and the checker does not require the full canonical field set.

The repository needs one decision-record mechanism: frontmatter is the machine-readable projection,
body metadata is the human-readable mirror, and generated artifacts derive from primary records.

---

## Goals / Non-Goals

**Goals:**

- Define one canonical frontmatter schema for primary ADR and DEC files.
- Keep semantic decision versioning separate from editorial schema review.
- Enforce complete field presence and metadata mirroring in the existing metadata checks.
- Keep the decision update command's rewritten frontmatter compliant with the stricter schema.

**Non-Goals:**

- Change which subjects belong to ADR versus DEC.
- Introduce a second decision-record authoring workflow.
- Rewrite historical OpenSpec archive text.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - Decision-record quality gates under `di-effect docs check quality`.
  - Generated README and dependency-map synchronization.
  - The guarded `di-effect docs decision update` authoring command.

- Rejected parallel workflow:

  - A separate ADR-only frontmatter migration path is rejected because ADR and DEC already share the
    same lifecycle concepts and artifacts. Keeping two schemas would preserve the exact split this
    change removes.

---

## Decisions

- Canonical primary-record frontmatter contains `id`, `kind`, `status`, `owner`, `date`,
  `decision_version`, `decision_changed`, `record_reviewed`, `summary`, `supersedes`,
  `superseded_by`, and `links`.
- `owner`, `date`, `decision_version`, `decision_changed`, `record_reviewed`, and `summary` are
  non-empty. `supersedes`, `superseded_by`, and `links` may be empty because absence of an edge or
  implementation link is valid.
- The metadata checker validates body/frontmatter equivalence for status, decision date, semantic
  version, semantic change date, review date, and normalized supersession IDs. Supersession graph
  target validation remains in `decision-integrity`.
- Unexpected top-level primary frontmatter keys are failures, including legacy `Status`, `Date`, or
  `updated`, because they reintroduce split authority.
- This is a schema and mechanism correction, not a semantic decision amendment. Existing records
  repaired only for missing frontmatter keys do not receive a new `Decision Change Ledger` row.

---

## Risks / Trade-offs

- Risk: Stricter checking can expose old partial records. Mitigation: repair the known missing keys
  before enabling the stricter rule and keep empty optional keys valid.
- Risk: A flat key allow-list might reject future valid fields too early. Mitigation: extend the
  canonical schema deliberately through the same document-lifecycle capability instead of allowing
  silent drift.

---

## Migration Plan

- Repair missing `supersedes` or `superseded_by` keys in existing DEC records.
- Replace boolean frontmatter toggles with a schema contract in the shared metadata checker.
- Update operating-model and README/template text to describe the canonical schema.
- Run ADR/DEC metadata checks, decision integrity, decision artifacts, OpenSpec validation, and
  changed-scope policy.

---

## Open Questions

- None. The work reuses the existing decision-record lifecycle owner.
