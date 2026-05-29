# Proposal: Rules Contract Classification Closure

---

## Why

The rules surface already has one tracked guide contract policy under
`.config/tooling/repo/agent_guide_contract.toml`. Current live rules documents are all covered by
that policy, but `di-effect control-plane check guide` does not prove that future `rules/**/*.md`
files must be classified by the policy before they can merge.

That leaves a narrow growth path where a new rules document could receive only generic heading
checks while bypassing the `Contract` table and marker obligations.

---

## What Changes

In scope:

- Treat rules Markdown as classified only when it is one of the base rule entrypoints, a declared
  `rule_surface`, or a path matched by `rule_contracts.path_globs`.
- Make `di-effect control-plane check guide` report any unclassified live `rules/**/*.md` document.
- Add focused tests for classified and unclassified rule documents.

Out of scope:

- Adding new rule documents.
- Changing the current rule taxonomy or moving existing rules.
- Adding a second rules registry.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=rules-contract-classification; reuse=extend; change=agent guide
  contract checks close the live rules Markdown classification set

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_guide.py`

- Interfaces, migrations, or operational risks:

  - Existing rules documents already classify cleanly.
  - Future rules documents must be added through the existing policy categories rather than as
    ungoverned side files.
