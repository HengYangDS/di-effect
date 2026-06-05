# Proposal: official-surface-reuse-authority-wording

---

## Why

The live `official-surface-reuse` spec was narrowed from broad "source of truth" wording to
authority wording that better matches the additive OpenSpec reuse contract. The live spec change
landed before its archived delta, leaving `live-spec-diff` without matching change evidence.

---

## What Changes

In scope:

- Preserve an archived OpenSpec delta for the `official-surface-reuse` wording change.
- Record the current requirement text that treats official OpenSpec surfaces as semantic authority
  while repo-local checks remain additive.

Out of scope:

- Changing live `official-surface-reuse` requirements beyond the already-landed wording.
- Reworking repo-local OpenSpec lifecycle behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-surface-reuse`: subject=official-openspec-authority-wording; reuse=extend;
  change=records semantic-authority wording for official OpenSpec surfaces while preserving
  additive repo-local checks; facet:surface=openspec; facet:consumer=agent

---

## Impact

- Affected surfaces:

  - `openspec/specs/official-surface-reuse/spec.md`
  - OpenSpec live-spec-diff evidence

- Validation:

  - `di-effect repo openspec check live-spec-diff`
  - `di-effect repo openspec archive-layout --check`
  - `di-effect repo openspec official validate --all`
