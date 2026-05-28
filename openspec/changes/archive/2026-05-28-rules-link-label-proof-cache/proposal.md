# Proposal: Rules Link Label Proof Cache

---

## Why

The repository already has one semantic Markdown link-label policy under
`.config/tooling/repo/doc_native_markdown.toml`, and `di-effect docs check content reference-labels`
uses it to reject generic visible labels such as `source` and `reference`.

Two mechanisms still diverge:

- `di-effect control-plane check guide` validates rules and agent entrypoints but does not reuse the
  semantic link-label validator, even though rules treat link text as part of the rule interface.
- The policy step for `reference-labels` has no dedicated step identity or preflight cache binding,
  while adjacent Markdown checks do.

This is a convergence gap in existing governance, not a new rules engine or a new documentation
surface.

---

## What Changes

In scope:

- Reuse the existing semantic Markdown reference-label validator from the agent guide contract check
  for live rules and agent guidance surfaces.
- Add a dedicated policy step identity and preflight cache binding for the Markdown reference-label
  step.
- Include the validator and native Markdown policy inputs in preflight cache fingerprints.
- Add focused regression tests for guide-check enforcement and policy cache parity.

Out of scope:

- Renaming every existing Markdown reference definition label such as `[ref-1]`.
- Adding a second link style policy or rules linter.
- Rewriting archived records.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-link-label-governance; reuse=extend; change=agent guide
  contract checks reuse the native Markdown semantic link-label policy for rules and agent surfaces
- `proof-lane-execution`: subject=markdown-reference-label-proof-step; reuse=extend; change=policy
  execution gives the reference-label step a stable identity and cache preflight parity

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/docs/content/markdown/reference_labels/validation.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/slices/docs.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/model/step_identity/workflow/docs.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight/docs.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/step_policy/registry.py`
  - focused unit tests for guide checks, docs policy slices, and docs preflight caches

- Interfaces, migrations, or operational risks:

  - Public command names stay unchanged.
  - Existing Markdown policy remains the sole machine owner for generic link labels.
  - Archive paths remain skipped by the reference-label checker.
