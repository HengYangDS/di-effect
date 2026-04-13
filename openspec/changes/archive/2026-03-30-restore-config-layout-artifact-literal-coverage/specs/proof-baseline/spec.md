# Delta for proof-baseline

______________________________________________________________________

## ADDED Requirements

### Requirement: Config-Layout Artifact Default Governance Keeps Regression Coverage

The proof baseline MUST keep targeted regression coverage for the live config-layout artifact default policies that govern OpenSpec and collaboration artifact families.

#### Scenario: targeted proof covers governed OpenSpec and collaboration artifact families

- GIVEN [`scripts/checks/check_config_layout.py`](../../../../../../scripts/checks/check_config_layout.py)
  governs OpenSpec, handoff, agentic, compliance, and maintenance artifact literals through shared
  defaults modules
- WHEN the targeted config-layout proof suite runs
- THEN the suite MUST assert literal violations for non-default modules in each governed artifact family
- AND the suite MUST exempt
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py`](../../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py)
- AND the suite MUST exempt
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_artifact_defaults.py`](../../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_artifact_defaults.py)
