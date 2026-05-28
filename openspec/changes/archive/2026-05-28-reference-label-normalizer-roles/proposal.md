# Proposal: Reference Label Normalizer Roles

---

## Why

The semantic reference-label gate rejects bare `source` and `reference` link text, but the Markdown
reference-break normalizer still falls back to `([reference][ref-*])` for targets it cannot
classify. That creates a construction-time path that can reintroduce labels the checker already
forbids.

This is a narrow mechanism gap, not a request for another rules layer or a broad documentation
rewrite. The existing policy and checker are the authority; the normalizer must stop generating
their rejected shape.

---

## What Changes

In scope:

- Extend the existing normalizer role classifier for repo surfaces that were previously left
  unclassified.
- Use concrete target identity as the fallback label when no semantic role applies.
- Keep the reference-label policy and docs checker as the single validation authority.
- Add focused regression tests and tighten the live `document-lifecycle` scenario.

Out of scope:

- Rewriting archived historical records.
- Adding a new Markdown rules engine.
- Turning suggested role labels into a closed allowlist.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-labels; reuse=extend; change=reference-break
  normalization emits semantic role labels or concrete target labels instead of forbidden generic
  labels

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown/reference_breaks.py`
  - `tests/unit/di_effect_tooling/docs/normalize/markdown/test_reference_breaks.py`
  - `.config/tooling/repo/doc_native_markdown.toml`
  - `docs/guides/reference/documentation-style-guide.md`
  - `openspec/specs/document-lifecycle/spec.md`

- Interfaces, migrations, or operational risks:

  - Public commands stay unchanged.
  - The normalizer remains a formatter; the docs content checker remains the enforcement gate.
