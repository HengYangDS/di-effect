# Proposal: OpenSpec Stable Anchor Diagnostics

---

## Why

Live spec heading titles are review and delta anchors. Phase 1 prevents exact duplicates and blank
headings, but titles can still collide after common Markdown anchor normalization when they differ
only by case, punctuation, or repeated whitespace.

That leaves a stable-reference gap: two headings can appear unique in prose while producing the same
practical anchor for humans and generated documentation.

---

## What Changes

In scope:

- Extend live spec topology diagnostics with normalized heading anchor collision checks.
- Report requirement collisions within one capability spec.
- Report scenario collisions within and across capability specs.
- Add focused regression tests and update the accepted `openspec-validation` spec.

Out of scope:

- Requiring explicit machine-readable IDs on every requirement or scenario.
- Rewriting existing live spec headings unless a collision is detected.
- Changing official OpenSpec CLI semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-stable-anchor-diagnostics; reuse=extend;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local; change=repo-local spec
  topology validation detects normalized heading anchor collisions before they become ambiguous
  delta or documentation references.

---

## Impact

- Affected code/tests:

  - OpenSpec spec validation helpers.
  - Focused OpenSpec validation tests.
  - The `openspec-validation` capability spec and archived change record.

- Interfaces, migrations, or operational risks:

  - The existing `di-effect repo openspec check spec-topology` command remains the public gate.
  - Diagnostics remain read-only; renames still require explicit OpenSpec changes.
