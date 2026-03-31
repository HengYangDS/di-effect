# Proposal: Eliminate public/private alias shims

---

## Why

The repository already claims strong SSOT, DRY, and public/private boundary discipline, but a repo-wide naming anti-pattern still slipped through:

- canonical shared names were implemented as private symbols and then re-exposed with `public = _public`
- private modules or helpers were imported as public local names such as `from pkg import _helper as helper`

That structure is not harmless style noise. It creates two names for one semantic role, weakens grepability and review clarity, and lies about boundary intent. If a symbol is canonical enough to be shared under a public name, the definition site should carry that canonical name directly.

This cleanup is intentionally local-first. The repository should fail these violations inside task worktrees, pre-commit, and policy execution before any remote PR workflow becomes relevant.

---

## What Changes

In scope:

- remove repo-wide same-name `public = _public` shims from governed Python sources
- remove equivalent top-level private-import alias variants that disguise `_private` names as public local names
- rename canonical shared helpers so their definition sites use the real public names directly
- keep bounded compatibility handling explicit where needed instead of using silent alias shells
- add one AST-backed proof gate for these patterns and wire it into repo-local policy and pre-commit execution
- add targeted regression coverage and an OpenSpec delta for the new invariant

Out of scope:

- eliminating every cross-module private access pattern in the repository
- renaming intentionally private symbols that remain private and are not disguised as public
- introducing remote-only governance or vendor-specific lint backends as the enforcement authority

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=repo-local proof gates MUST fail Python sources that disguise private implementations through same-name public alias shims or public aliases of private imports, while keeping dunder-module imports out of scope for this rule; facet:lifecycle=validation; facet:surface=cli,schema; facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-cli/src/di_effect_cli/cli.py`](../../../packages/di-effect-cli/src/di_effect_cli/cli.py)
  - [`packages/di-effect-compat/src/di_effect_compat/pydantic.py`](../../../packages/di-effect-compat/src/di_effect_compat/pydantic.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/docs/paths.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/docs/paths.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_hardening_opportunity_engine.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_hardening_opportunity_engine.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py)
  - [`scripts/checks/check_public_private_alias_shims.py`](../../../scripts/checks/check_public_private_alias_shims.py)
  - [`scripts/checks/check_package_init_boundaries.py`](../../../scripts/checks/check_package_init_boundaries.py)
  - [`scripts/generate/generate_completions.py`](../../../scripts/generate/generate_completions.py)
  - [`scripts/maintenance/_refactor_ssot_signals.py`](../../../scripts/maintenance/_refactor_ssot_signals.py)
  - [`scripts/maintenance/_refactor_structural_signals.py`](../../../scripts/maintenance/_refactor_structural_signals.py)
  - [`scripts/run/policy/step_catalog.py`](../../../scripts/run/policy/step_catalog.py)
  - [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)
  - [`.pre-commit-fast.yaml`](../../../.pre-commit-fast.yaml)
  - [`tests/unit/scripts/test_check_public_private_alias_shims.py`](../../../tests/unit/scripts/test_check_public_private_alias_shims.py)
  - [`tests/unit/di_effect_cli/test_run_policy.py`](../../../tests/unit/di_effect_cli/test_run_policy.py)
  - [`openspec/specs/proof-baseline/spec.md`](../../specs/proof-baseline/spec.md)

- Interfaces, migrations, or operational risks:

  - no remote lifecycle or public product interface change is intended
  - compatibility surfaces that must preserve legacy spellings should use explicit compatibility routing, not `public = _private` shells
