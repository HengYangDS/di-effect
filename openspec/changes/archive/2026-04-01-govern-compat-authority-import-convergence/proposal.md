# Proposal: govern-compat-authority-import-convergence

---

## Why

The repository already has two separate compat governance surfaces: `compat_capability_authority`
models which compatibility capabilities are canonical, and `compat_imports` bans direct raw imports
that should route through those canonical surfaces.

At the documented baseline, those policy files can drift independently. A capability can be marked
canonical in the authority catalog without proving that `compat_imports` actually bans the
underlying stdlib, backport, runtime, or wrapper-only raw imports.

---

## What Changes

In scope:

- Extend the compatibility-authority catalog with structured import-governance coverage metadata for
  compat capabilities.
- Make `check_compat_imports` fail policy drift when canonical compat authorities are missing the
  corresponding raw-import bans in `compat_imports`.
- Make `check_compat_imports` fail policy drift when `stdlib_same_name` authorities are missing the
  matching disallowed `di_effect_foundation.<module>` shim entries.
- Refresh `compat_imports.toml`, targeted tests, and proof-baseline deltas for the stronger
  convergence contract.

Out of scope:

- New compatibility capabilities beyond cataloging import governance for the existing authorities.
- Changes to repo code that already routes through the canonical compat surfaces.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=compat authority catalog and compat import policy must stay aligned so
  canonical compat capabilities cannot coexist with ungoverned raw provider imports;
  facet:surface=cli,docs,schema; facet:consumer=human,agent

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/compat_capability_authority.toml`
  - `.config/tooling/repo/compat_imports.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/imports/portability.py
    ```

  - `tests/unit/di_effect_tooling/test_compat_capability_authority_policy.py`
  - `tests/unit/di_effect_tooling/test_compat_imports_policy.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/governance_kernel/checks/test_check_wrapper_contracts.py
    ```

  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - Future compat authorities must declare the raw import surfaces that policy must ban.
  - Compat import policy drift now fails proof before raw-provider loopholes can persist.
