---
id: CHG-20260305-policy-externalization-artifacts-and-registry-checks
status: accepted
owner: unassigned
date: 2026-03-05
summary: Externalized additional repository check defaults into TOML policy files under `.config/tooling/repo/`.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy Externalization for Artifacts and Registry Checks

---

## Summary

- Externalized additional repository check defaults into TOML policy files under `.config/tooling/repo/`.
- Added policy loader modules for artifacts, compat imports, and doc registry checks.
- Added policy loader modules for optional dependencies, doc freshness, and pipeline specs checks.
- Updated check scripts and tests to consume the new policy-backed constants.
- Kept strict gates aligned with section-governance, script-literal, and format-selection constraints.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.config/tooling/repo/artifacts.toml](../../../../.config/tooling/repo/artifacts.toml)
- [.config/tooling/repo/compat_imports.toml](../../../../.config/tooling/repo/compat_imports.toml)
- [.config/tooling/repo/doc_registry.toml](../../../../.config/tooling/repo/doc_registry.toml)
- [.config/tooling/repo/optional_dependencies.toml](../../../../.config/tooling/repo/optional_dependencies.toml)
- [.config/tooling/repo/doc_freshness.toml](../../../../.config/tooling/repo/doc_freshness.toml)
- [.config/tooling/repo/pipeline_specs.toml](../../../../.config/tooling/repo/pipeline_specs.toml)
- [packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/compat_imports_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/compat_imports_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/optional_dependencies_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/optional_dependencies_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/doc_freshness_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/doc_freshness_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/pipeline_specs_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/pipeline_specs_policy.py)
- [scripts/checks/check_compat_imports.py](../../../../scripts/checks/check_compat_imports.py)
- [scripts/checks/check_doc_registry.py](../../../../scripts/checks/check_doc_registry.py)
- [scripts/checks/check_optional_dependencies.py](../../../../scripts/checks/check_optional_dependencies.py)
- [scripts/checks/check_doc_freshness.py](../../../../scripts/checks/check_doc_freshness.py)
- [scripts/checks/check_pipeline_specs.py](../../../../scripts/checks/check_pipeline_specs.py)

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m scripts.checks.check_config_layout`
- `python -m scripts.checks.check_script_literals`
- `python -m scripts.run.run_mypy`
- `python -m scripts.run.run_policy --mode full`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
