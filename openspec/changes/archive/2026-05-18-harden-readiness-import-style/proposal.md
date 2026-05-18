# Proposal: Harden Readiness Import Style

---

## Why

Strict branch publication rejected a transition-readiness test import that bound the readiness CLI
module namespace through its parent package. The runtime behavior is unchanged, but the repository
proof lane requires tests and governed support code to import concrete module namespaces by their
full module path.

This change records the readiness-specific proof expectation and repairs the affected test import so
the adapter-backed observe/advise work can publish cleanly.

---

## What Changes

In scope:

- Replace the transition-readiness test import with a direct concrete module namespace import.
- Extend the strict-push import-style proof scenario to cover readiness CLI module aliases.
- Validate the changed test and proof surface.

Out of scope:

- Changing readiness runtime behavior.
- Adding package-root aliases, forwarding imports, or compatibility shells.
- Relaxing the strict-push import-style rule.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-import-style; reuse=extend; change=readiness CLI
  module aliases in tests must bind the concrete module namespace directly;
  facet:lifecycle=validation; facet:authority=repo-local

---

## Impact

- Affected tests:

  - `tests/unit/di_effect_tooling/repo/transition_packs/test_readiness.py`

- Interfaces, migrations, or operational risks:

  - No runtime interface changes.
  - Strict push remains the authority for import-style publication hygiene.
