# Proposal: Documentation Provenance Label Policy

---

## Why

The repository already rejects generic Markdown link labels such as `source`, but live documents can
still encode the same ambiguity as adjacent prose, for example `source:` before a linked
implementation path. That leaves provenance links visually inconsistent even though the semantic
link-label gate is clean.

This should converge in the existing Markdown reference-label policy instead of becoming another
docs style checker.

---

## What Changes

In scope:

- Extend semantic reference-label validation so generic provenance prefixes such as `source:` are
  rejected when they label a linked or path-like target.
- Rewrite the live CI/runbook provenance examples to use semantic role labels such as
  `Implementation`.
- Add focused tests and OpenSpec coverage for the new rule.

Out of scope:

- Rewriting archived historical records.
- Renaming reference keys across broad documentation families.
- Adding a separate documentation style policy or rules engine.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=documentation-provenance-labels; reuse=extend; change=generic prose
  provenance labels are governed by the semantic reference-label policy; facet:surface=docs

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/markdown/reference_labels.py`
  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`
  - `.config/ci/README.md`
  - `docs/guides/reference/runbook-registry-justfile-and-ci.md`

- Interfaces, migrations, or operational risks:

  - `di-effect docs check content reference-labels` gains a stricter live-document finding for
    generic provenance prefixes attached to linked or path-like targets.
