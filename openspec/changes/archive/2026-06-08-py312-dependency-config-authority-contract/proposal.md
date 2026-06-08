# Proposal: Py312 Dependency Config Authority Contract

## Why

The Python 3.12+ dependency posture is documented in BP-037, and `provider-boundaries` already says
framework selection must use the retirement matrix before promotion. The remaining gap is that
several decisions are still prose-only:

- requirements files are projections, not version authority;
- Pydantic remains optional unless a governed promotion change proves otherwise;
- `pydantic-settings` can only be an edge settings provider;
- Great Expectations and Soda cannot own quality meaning; and
- `attrs.frozen` remains the default value-object mechanism unless a dataclass slice has a concrete
  bootstrap or external-interface reason.

Those decisions need a small versioned contract so repo tooling can consume one object shape instead
of re-reading blueprint prose.

## What Changes

- Add dependency/config authority contract records under `di-effect-contracts`.
- Validate requirements projection authority, config format authority, value-object posture, and
  framework admission posture.
- Add focused contract tests for requirements projection SSOT, TOML/JSON/YAML rules,
  `attrs`/dataclass rules, Pydantic optionality, `pydantic-settings` edge-only admission, and
  GX/Soda probe-only quality posture.

## Non-Goals

- No dependency upgrade or resolver refresh.
- No broad rewrite of requirements files.
- No promotion of Pydantic, `pydantic-settings`, Great Expectations, Soda, or Pandera.
- No new package manager, config DSL, or quality framework.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `provider-boundaries`: subject=dependency-config-authority-contract; reuse=extend; change=the
  framework retirement matrix exposes versioned records for requirements projection authority,
  config format authority, Python value-object posture, and framework admission;
  facet:surface=schema;
  facet:lifecycle=validation; facet:authority=repo-local

## Impact

- Path:

  ```text
  packages/di-effect-contracts/src/di_effect_contracts/repo/providers/dependency_config_authority/
  ```

- `tests/unit/di_effect_contracts/test_dependency_config_authority.py`
- `openspec/specs/provider-boundaries/spec.md`
