# Design: Automate Decision Record Governance

## Thesis

ADR and DEC are durable decision records. Their primary files remain the authority for decision text,
but indexes, dependency maps, and reverse implementation-link views are projections. A projection
that can be derived must be generated or checked from the authority, not maintained by memory.

## Decisions

### Decision 1: Generated Decision Artifacts

Add a shared decision-artifact runtime that can render and check:

- ADR README index tables;
- DEC README index tables;
- ADR dependency-map rows;
- DEC dependency-map rows.

The sync command rewrites only bounded generated blocks. Surrounding guidance stays authored.

### Decision 2: Code-Link Impact Text

Keep implementation paths authored, but require a third impact column on forward mapping rows. The
impact text explains why the selected implementation path is governed by the decision. Reverse rows
stay generated from paths and decision IDs.

### Decision 3: ADR Frontmatter Convergence

ADR primary records adopt the DEC-style frontmatter contract:

- `id`
- `kind`
- `status`
- `owner`
- `date`
- `decision_version`
- `decision_changed`
- `record_reviewed`
- `summary`
- `supersedes`
- `superseded_by`
- `links`

The body remains the human-readable authority. Frontmatter is the machine projection that must match
body metadata.

### Decision 4: Decision Update CLI

Add one CLI that updates a single decision record and then refreshes derived decision artifacts. The
CLI is intentionally narrow: it updates semantic decision metadata and latest ledger row, not the
full prose body. Broader decision rewrites still require normal editing plus checks.

### Decision 5: Single-Writer Remediation

Keep the invariant, but improve the evidence:

- classify the current process ancestry;
- mark sessions whose cwd no longer exists as stale;
- show other active sessions separately;
- keep the check read-only;
- tell operators to close or move sessions, not kill them, unless the process is stale and they
  intentionally terminate it outside the check.

## Validation

- Unit tests cover artifact rendering/checking, impact-column validation, decision update behavior,
  ADR frontmatter enforcement, and single-writer session classification.
- Focused CLI checks pass before policy.
- Final policy runs on the branch diff.
