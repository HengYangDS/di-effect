# Proposal: Harden Decision Record Machine Truth

---

## Why

ADR and DEC records now share one frontmatter schema, but the mechanism still has two weaker
surfaces.

First, the metadata checker validates field presence and mirroring, but it does not enforce the
canonical field order or the frontmatter-to-H1 boundary. That leaves room for machine-readable
records to drift into many visually similar shapes.

Second, generated ADR/DEC indexes still derive their version and status columns from body metadata,
even though frontmatter is the machine projection. That keeps a split-authority path alive. The body
metadata should remain the human mirror; generators should read the machine source.

Finally, implementation-link forward rows require an impact cell but still permit generic filler
such as `Governs ADR-001 implementation paths.` Those rows satisfy shape while failing to explain
why the decision owns the listed paths.

---

## What Changes

In scope:

- Enforce canonical ADR/DEC frontmatter field order and one blank line before the H1.
- Derive generated ADR/DEC index metadata from canonical frontmatter rather than body metadata.
- Reject generic or placeholder implementation-link impact cells.
- Replace current ADR/DEC implementation-link filler impact text with concrete path-bound impact
  statements.
- Update the decision-record operating model and closeout plan so the documented mechanism matches
  the enforced mechanism.

Out of scope:

- Changing ADR/DEC IDs, titles, statuses, or semantic decision versions.
- Replacing the authored forward implementation-link registries with generated forward rows.
- Changing supersession graph semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-machine-truth; reuse=extend; change=ADR/DEC primary
  records MUST keep canonical ordered frontmatter, generated decision artifacts MUST derive machine
  metadata from frontmatter, and implementation-link impact cells MUST be concrete rather than
  placeholder text; facet:surface=docs,cli; facet:lifecycle=authoring,validation;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Focused unit tests for frontmatter ordering, frontmatter/H1 spacing, artifact generation from
  frontmatter, and implementation-link impact placeholder rejection.
- ADR/DEC metadata, artifact, integrity, and implementation-link checks.
- Docs registry, artifact-control, toctree, OpenSpec, ruff, mypy, and changed-scope closeout gates.
