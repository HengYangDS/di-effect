# Proposal: Rules Coverage Projection Sync

---

## Why

`rules/README.md` already declares its surface coverage table as a checked projection of the RepoOS
ontology. The contract checker can detect drift, but the canonical RepoOS generator only writes the
compiled JSON and generated Markdown summary. That leaves the rules projection as a manual copy step
after ontology edits.

This is a DRY/SSOT gap in an existing mechanism. The change should extend the ontology projection
chain instead of adding a new rules policy or another checker family.

---

## What Changes

In scope:

- Move the surface coverage matrix rendering into a RepoOS projection helper.
- Reuse that helper from the existing agent guide contract check.
- Let `di-effect repo ontology generate` update the bounded generated block inside `rules/README.md`
  when the rules root exists.
- Let `di-effect repo ontology generate --check` report drift for that same bounded block.

Out of scope:

- Changing the RepoOS ontology taxonomy.
- Rewriting rules prose outside the marked generated block.
- Adding a new rules engine, policy file, or public command.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=rules-coverage-projection; reuse=extend; change=RepoOS ontology
  generation owns the bounded `rules/README.md` surface coverage projection used by agent guide
  contract checks

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology/rules_projection.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology/generation.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `tests/unit/di_effect_tooling/repo_ontology/test_rules_projection.py`
  - `tests/unit/di_effect_tooling/repo_ontology/test_generation.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Public command stays `di-effect repo ontology generate`.
  - The generator rewrites only the bounded `repoos:surface-coverage` block.
  - Existing `di-effect control-plane check guide` remains the rules contract gate.
