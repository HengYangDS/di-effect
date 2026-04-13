# Proposal: Adopt deptry-backed dependency audits for governed packages

## Why

The repository already governs dependency declarations, optional extras, version floors, and lock
consistency, but it still lacks a mature package-level backend that proves runtime imports match
declared dependencies. That leaves one tool-first gap:

- missing direct dependencies can hide behind transitive installs; and
- transitive imports can pass local checks without any repo-owned gate failing before merge.

The existing `tool-first` principle currently waives `deptry` through a central exception because no
canonical runner, policy surface, or proof-lane integration exists yet.

______________________________________________________________________

## What Changes

- add a tracked repo policy for `deptry` adoption, package discovery, stable ignore codes, and
  bounded per-package rule waivers
- add a canonical `run_deptry` runner that executes `deptry` per governed package, supports
  changed-only scope, and renders repo-native failure summaries from JSON output
- wire `deptry` into fast pre-commit and policy execution so dependency hygiene fails before merge
- publish `deptry` as active principle-backend evidence and retire its temporary central exception
- normalize the validated direct runtime dependency gap (`PyYAML`) uncovered during adoption

Out of scope:

- adopting `semgrep` or `jscpd` in the same increment
- enabling noisy `DEP002`/`DEP005` findings before repository semantics are tightened further

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=proof lanes MUST run a canonical deptry-backed dependency audit for
  governed packages and MUST fail missing direct dependencies, transitive dependency imports, and
  misplaced dev dependencies through repo-owned policy before merge; facet:lifecycle=commit,validation;
  facet:surface=cli,inventory; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- `.config/tooling/repo/config_layout.toml`
- `.config/tooling/repo/deptry.toml`
- `.config/tooling/repo/deptry.toml.meta.toml`
- `.config/tooling/repo/lint_gates.toml`
- `.pre-commit-config.yaml`
- `.pre-commit-fast.yaml`
- `.config/requirements/requirements-dev.lock`
- `.config/requirements/requirements-dev.txt`
- `docs/_generated/governance_mapping.md`
- `docs/_generated/quality_tooling_inventory.md`
- `packages/di-effect-tooling/src/di_effect_tooling/lint/_gate_policy_sections.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/deptry_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_principles.py`
- `packages/di-effect-tooling/pyproject.toml`
- `pyproject.toml`
- `scripts/run/policy/step_builder.py`
- `scripts/run/policy/step_catalog.py`
- `scripts/run/run_deptry.py`
- `system/exceptions.toml`
- `tests/unit/di_effect_tooling/test_deptry_policy.py`
- `tests/unit/scripts/test_check_config_layout.py`
- `tests/unit/scripts/test_generate_quality_tool_inventory.py`
- `tests/unit/scripts/test_run_deptry.py`
- `tests/unit/scripts/test_run_policy_steps_contracts.py`
- `tests/unit/scripts/test_run_policy_steps_scope.py`
- `var/reports/governance/governance-mapping.json`
- `var/reports/quality/quality_tooling_inventory.json`
