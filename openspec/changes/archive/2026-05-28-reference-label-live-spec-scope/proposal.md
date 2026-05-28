# Proposal: Reference Label Live Spec Scope

---

## Why

The semantic reference-label check rejected generic `source` link text in governed docs, but its
default scan still used the docs root. Live OpenSpec specs could keep the same generic labels
without failing the default check or policy lane.

This is a mechanism gap, not a prose gap: one documented rule had narrower execution scope than the
live governed Markdown surface it claimed to protect.

---

## What Changes

In scope:

- Extend the default `reference-labels` scan to live governed Markdown across the repository.
- Keep archived records skipped so historical evidence is not rewritten.
- Replace live OpenSpec spec `source` link labels with semantic role labels.
- Add focused tests proving the default scan catches non-docs live Markdown.

Out of scope:

- Rewriting archived OpenSpec or docs records.
- Adding a new rules layer or a second documentation-policy store.
- Changing link targets, Markdown link validity rules, or OpenSpec lifecycle semantics.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-labels; reuse=extend; change=semantic
  reference-label validation applies by default to live governed Markdown outside `docs/` while
  archive paths remain excluded
- `proof-baseline`: subject=proof-baseline-spec-reference-labels; reuse=reuse; change=live proof
  baseline spec references use semantic role labels instead of generic `source`
- `proof-lane-execution`: subject=proof-lane-spec-reference-labels; reuse=reuse; change=live proof
  lane spec references use semantic role labels instead of generic `source`

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/docs/content/markdown/reference_labels/validation.py
    ```

  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`
  - `openspec/specs/document-lifecycle/spec.md`
  - `openspec/specs/proof-baseline/spec.md`
  - `openspec/specs/proof-lane-execution/spec.md`
  - `docs/guides/reference/documentation-style-guide.md`

- Interfaces, migrations, or operational risks:

  - The public command remains `di-effect docs check content reference-labels`.
  - Full/default scans read more Markdown files, but the scan is single-pass text matching and uses
    the existing Markdown fingerprint cache.
  - Explicit path arguments keep their existing narrow behavior.
