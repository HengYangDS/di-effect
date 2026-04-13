# Proposal: govern-compat-import-authority-derivation

______________________________________________________________________

## Why

`compat_imports` became a second rule catalog for facts that already belong to stronger authorities.
Compat raw-import bans are owned by `compat_capability_authority`, while typing backport rules are
owned by python-version compatibility policy.

Keeping a standalone `compat_imports` policy means the repository keeps solving drift after the
fact instead of removing the duplicated authority. That is the wrong shape for governed policy.

______________________________________________________________________

## What Changes

In scope:

- Retire `.config/tooling/repo/compat_imports.toml` and its loader/test surfaces.
- Derive compat raw-import bans and same-name shim bans directly from
  `compat_capability_authority`.
- Move typing-backport symbols, canonical module, dependency requirement, and extra root coverage
  into `py36_compat`.
- Refactor `check_compat_imports` to read only the canonical authority policies.
- Refresh proof-baseline requirements, config registration, and governance docs for the retired
  duplicate policy surface.

Out of scope:

- New compat capabilities beyond the current authority catalog.
- Replacing `check_compat_imports` with a different proof entrypoint.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=compat import governance derives from canonical authority policies rather
  than a duplicate compat-import catalog; facet:surface=cli,docs,schema; facet:consumer=human,agent

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/compat_capability_authority.toml`
  - `.config/tooling/repo/config_layout.toml`
  - `.config/tooling/repo/py36_compat.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py`
  - `scripts/checks/check_compat_imports.py`
  - `tests/unit/di_effect_tooling/test_py36_compat_policy.py`
  - `tests/unit/scripts/test_check_compat_imports.py`
  - `tests/unit/scripts/test_check_config_layout.py`
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - `DI_EFFECT_COMPAT_IMPORTS_POLICY_PATH` is removed as a supported override.
  - Repo-local tooling that still expects `compat_imports.toml` must migrate to authority-derived
    behavior through `compat_capability_authority` and `py36_compat`.
