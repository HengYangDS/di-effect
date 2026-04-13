# Design: Govern compat provider dependency authority

______________________________________________________________________

## Context

The repository already solved the harder part of compat governance: a tracked
`compat_capability_authority.toml` policy records which module is the canonical authority for each
governed compatibility capability. A separate proof gate then uses that registry to reject
redundant wrapper implementations.

Raw provider dependency ownership still lagged behind that model. The dependency rule lived in a
separate assembly policy as `core_forbidden_external_dependencies = ["attrs"]`, which encoded one
symptom for one package instead of the actual invariant. That made the policy incomplete in two
ways:

- it covered only `attrs`, even though `di-effect-compat` already owns several other raw provider
  dependencies such as `tomli`, `backports.zoneinfo`, and `importlib_metadata`
- it forced dependency ownership to be reviewed in a second policy surface rather than in the
  canonical authority registry that already represents capability ownership

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- represent raw compat-provider dependency ownership in the existing canonical authority registry
- keep one single-owner rule for both wrapper authority and provider dependency ownership
- retire the old core-only attrs special case once the derived proof exists
- keep the assembly dependency checker as the proof surface for package metadata drift

**Non-Goals:**

- collapse every compat-related policy into one file in this branch
- replace deptry or broad dependency hygiene checks
- infer arbitrary duplicate implementations from source semantics alone

______________________________________________________________________

## Decisions

- Decision: extend the existing compatibility-authority policy instead of adding another dependency
  registry.
  Rationale: the canonical authority registry already owns the compatibility capability model; raw
  provider dependency ownership is another property of the same authority, not a second domain.
- Decision: store raw provider ownership as per-authority `raw_external_dependencies` metadata.
  Rationale: ownership stays reviewable in the same row as the canonical module, owner paths, and
  wrapper exceptions, which makes the contract easier to audit and extend.
- Decision: derive dependency proof from the authority registry inside
  `check_assembly_dependency_contracts.py`.
  Rationale: package dependency drift is still most naturally caught where package manifests are
  already evaluated, but the ownership source of truth should no longer live in that checker or in a
  second policy file.
- Decision: retire `core_forbidden_external_dependencies` entirely instead of keeping it as a shadow
  compatibility alias.
  Rationale: once the authority-derived proof exists, preserving the old rule would keep two active
  models for the same invariant and invite drift.

______________________________________________________________________

## Validation

- `python -m pytest tests/unit/di_effect_tooling/test_compat_capability_authority_policy.py tests/unit/di_effect_tooling/test_tier_dependencies_policy.py tests/unit/scripts/test_check_assembly_dependency_contracts.py tests/unit/scripts/test_check_tier_dependencies.py --no-cov`
- `python -m scripts.checks.check_assembly_dependency_contracts`
- `ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py packages/di-effect-tooling/src/di_effect_tooling/repo/tier_dependencies_policy.py scripts/checks/check_assembly_dependency_contracts.py tests/unit/di_effect_tooling/test_compat_capability_authority_policy.py tests/unit/di_effect_tooling/test_tier_dependencies_policy.py tests/unit/scripts/test_check_assembly_dependency_contracts.py tests/unit/scripts/test_check_tier_dependencies.py`
- `openspec validate govern-compat-provider-dependency-authority --type change`
- `openspec validate --specs`
