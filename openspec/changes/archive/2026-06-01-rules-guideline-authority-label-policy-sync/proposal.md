# Proposal: Rules Guideline Link Authority Convergence

---

## Why

The repository already rejects generic Markdown labels such as `source` and reuses one native
Markdown reference-label runtime from docs and guide checks. The remaining weakness is that the
guide contract can introduce a new authority or projection surface without proving that
`.config/tooling/repo/doc_native_markdown.toml` knows the canonical visible label for that target.

That leaves link-label governance dependent on memory: a path-shaped label such as
`rules/guidelines/` can appear in a projected rules table, and the checker has no reason to reject
it unless the target was already configured by hand.

## What Changes

In scope:

- Synchronize guide-contract authority and role labels with native Markdown canonical target labels.
- Add canonical target labels for active rules, guideline, AI Assistant projection, and machine
  policy directory targets used by the guide contract.
- Replace the remaining path-shaped guideline labels in active rule guidance with semantic role
  labels.
- Add focused tests proving the guide checker reports missing or incomplete canonical target-label
  policy.

Out of scope:

- A docs-wide rewrite of all non-authority links.
- A second Markdown parser or rules-only link checker.
- New rule authority layers or host-wrapper truth.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=authority-link-label-convergence; reuse=extend; change=guide
  contract authority and projection labels must be backed by native Markdown canonical target-label
  policy before active rules/guidelines/host-projection surfaces can pass guide validation;
  facet:surface=docs; facet:lifecycle=validation

## Impact

- Affected policy:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/repo/doc_native_markdown.toml`

- Affected docs:

  - [Rules System](../../../../rules/README.md)
  - [Development Guidelines](../../../../rules/guidelines.md)
  - [Scope and Boundary](../../../../rules/guidelines/decision/scope-boundary.md)

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/_authority_link_labels.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_guide_reference_labels.py`
  - `tests/unit/di_effect_tooling/test_doc_native_markdown_policy.py`
