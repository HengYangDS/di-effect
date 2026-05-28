# Proposal: Generic Reference Labels

---

## Why

The semantic reference-label gate rejects bare `source`, but live Markdown still contains
`([reference][ref-*])` labels. Those labels are still generic: they do not tell a reader whether the
target is an ADR, a connector section, a blueprint, proof evidence, or another concrete object.

This is a narrow checker-policy gap. The existing rule says visible link text is a semantic
contract; the validator should reject both generic labels and the live examples should use concrete
target identity.

---

## What Changes

In scope:

- Treat bare `reference` as a generic link label alongside `source`.
- Keep labels that contain concrete identity, such as `SSOT Reference Map`, valid.
- Replace the current live `([reference][ref-*])` examples with concrete target labels.
- Add focused regression coverage.

Out of scope:

- Rewriting archived records.
- Adding a new checker family or policy layer.
- Changing reference definitions, link target validation, or DocOS metadata semantics.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-labels; reuse=extend; change=reference-label
  validation rejects bare `reference` labels while preserving concrete labels that include the word
  reference

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/docs/content/markdown/reference_labels/validation.py
    ```

  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`
  - `openspec/specs/document-lifecycle/spec.md`
  - `docs/guides/reference/documentation-style-guide.md`
  - `docs/README.md`
  - `docs/planning/ir/ir-execution-plan/data-platform-scenario-mapping.md`
  - `docs/operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md`

- Interfaces, migrations, or operational risks:

  - The public command remains `di-effect docs check content reference-labels`.
  - Existing archive skipping remains unchanged.
