# Proof Baseline Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Quality Inventory Coverage Resolves Through Canonical Proof Entry Points

The quality tooling inventory MUST converge to zero uncovered scripts by modeling coverage through
canonical policy steps, tracked justfile entrypoints, and compatibility wrappers that delegate to
already-covered proof lanes.

#### Scenario: principle governance checks are published through tracked proof lanes

- GIVEN `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml` publishes `principle-registry-validate` and
  `principle-coverage-validate`
- AND `di_effect_tooling.repo.policy.step_catalog` publishes the same check entrypoints in the policy
  inventory surface
- WHEN `python -m scripts.generate.generate_quality_tool_inventory` rebuilds the inventory
- THEN both principle-governance checks MUST count as covered proof entrypoints
- AND the inventory MUST NOT treat those tracked entrypoints as uncovered script debt

### Requirement: Quality Inventory And Advisory Proof Surfaces Reuse Canonical Tooling Runtimes

Quality inventory generation and advisory proof surfaces MUST reuse canonical package-owned tooling
runtimes for external tool catalogs, script coverage, and rendered inventory output.

#### Scenario: principle backend coverage uses canonical evidence and central exceptions

- GIVEN a principle declares mature-tool backends in
  `.config/tooling/repo/meta/principles.toml`
- AND `system/exceptions.toml` carries an active exception with matching `tool_backend_ids`
- WHEN quality inventory generation or `check_quality_tooling_inventory` evaluates backend
  coverage
- THEN observed runners MUST normalize to canonical backend IDs
- AND tracked repo-path evidence MAY classify a backend as `adapted`
- AND an active matching central exception MAY classify a backend as `excepted` rather than
  `missing`
- AND missing backend IDs without a matching active exception MUST still fail the proof surface

#### Scenario: rendered quality inventory exposes principle backend coverage

- GIVEN principle backend coverage has been computed from canonical backend evidence
- WHEN quality inventory Markdown or governance scorecard projections are rendered
- THEN they MUST include principle backend counts and missing backend IDs
- AND they MUST report per-principle coverage through covered, excepted, partial, or missing
  status rather than collapsing all backend gaps into one undifferentiated metric
