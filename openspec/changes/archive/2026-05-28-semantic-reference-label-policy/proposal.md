# Proposal: Semantic Reference Label Policy

---

## Why

The reference-label checker now rejects bare `source` and `reference` labels, and live governed
Markdown is clean. The remaining governance gap is that the semantic link-label convention is split
between prose and hardcoded Python constants. That makes the rule harder to evolve without another
code edit and leaves no single machine-readable policy surface for the link-label anti-pattern.

This is a DRY and SSOT issue, not a request for a new linter family.

---

## What Changes

In scope:

- Add the semantic reference-label policy to the existing native Markdown policy file.
- Load generic labels and suggested semantic role labels from that policy in the existing checker.
- Keep archive skipping, path selection, command shape, and cache behavior unchanged except for
  adding the policy file to the cache fingerprint.
- Point documentation and rules prose at the machine policy instead of repeating the whole contract
  as independent truth.

Out of scope:

- Rewriting archived records.
- Enforcing a closed vocabulary for all valid labels.
- Adding a new config file, checker family, or policy engine.
- Reclassifying decision-ledger evidence anchors.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-labels; reuse=extend; change=semantic
  reference-label validation loads disallowed generic labels and suggested role labels from the
  existing native Markdown policy instead of hardcoded checker constants

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/docs/content/markdown/reference_labels/validation.py
    ```

  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`
  - `.config/tooling/repo/doc_native_markdown.toml`
  - `docs/guides/reference/documentation-style-guide.md`
  - `rules/README.md`
  - `openspec/specs/document-lifecycle/spec.md`

- Interfaces, migrations, or operational risks:

  - Public command remains `di-effect docs check content reference-labels`.
  - Existing archive skip remains unchanged.
  - Policy parse failures become checker failures instead of silently falling back to hardcoded
    labels.
