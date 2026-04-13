# Proof Baseline Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Quality Inventory Coverage Resolves Through Canonical Proof Entry Points

The quality tooling inventory MUST converge to zero uncovered scripts by modeling coverage through
canonical proof and operator entry surfaces, including policy steps, tracked justfile entrypoints,
tracked CI template commands, the runbook registry CLI inventory block, and compatibility wrappers
that delegate to already-covered proof or operator lanes.

#### Scenario: principle governance checks are published through tracked proof lanes

- GIVEN `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml` publishes `principle-registry-validate` and
  `principle-coverage-validate`
- AND `di_effect_tooling.repo.policy.step_catalog` publishes the same check entrypoints in the policy
  inventory surface
- WHEN `python -m scripts.generate.generate_quality_tool_inventory` rebuilds the inventory
- THEN both principle-governance checks MUST count as covered proof entrypoints
- AND the inventory MUST NOT treat those tracked entrypoints as uncovered script debt

#### Scenario: hosted smoke wrapper is published through tracked CI templates

- GIVEN tracked GitHub Actions and GitLab CI template sources execute
  `python -m scripts.run.run_mcp_smoke`
- WHEN quality inventory generation resolves direct script coverage
- THEN `scripts/run/run_mcp_smoke.py` MUST count as covered
- AND the inventory MUST NOT report the wrapper as uncovered run debt

#### Scenario: operator recovery wrapper is published through runbook CLI inventory

- GIVEN the tracked runbook registry CLI inventory publishes
  `python -m scripts.run.run_youtrack_admin_recovery`
- WHEN quality inventory generation resolves direct script coverage
- THEN `scripts/run/run_youtrack_admin_recovery.py` MUST count as covered
- AND the inventory MUST NOT require a separate uncovered allowlist entry for that operator
  surface

#### Scenario: arbitrary prose mentions do not count as coverage

- GIVEN a `scripts/run/` entrypoint is mentioned only in prose outside tracked CI template sources
  and the runbook CLI inventory block
- WHEN quality inventory generation resolves direct script coverage
- THEN that prose mention alone MUST NOT count as coverage
- AND maintainers MUST publish the command through one canonical tracked surface before the script
  is considered covered
