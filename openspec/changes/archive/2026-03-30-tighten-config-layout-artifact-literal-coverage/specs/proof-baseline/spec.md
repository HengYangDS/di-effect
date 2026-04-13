# Proof Baseline Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Artifact Path Defaults Use Shared Repository Contracts

Governed autonomy and opportunity workflows MUST use shared artifact-path defaults instead of ad
hoc tracked literals.

#### Scenario: Policy inspects a migrated script

- GIVEN a script covered by the artifact-path defaults policy
- WHEN the policy gate scans its tracked defaults
- THEN the script MUST resolve artifact paths through the shared defaults contract
- AND tracked `var/artifacts/...` literals are reported as violations

#### Scenario: Config-layout covers OpenSpec artifact defaults

- GIVEN [`scripts/checks/check_config_layout.py`](../../../../../../scripts/checks/check_config_layout.py)
  scans tracked Python sources for governed artifact-path literals
- WHEN a non-default module hard-codes an OpenSpec path under `var/artifacts/openspec/`
- THEN the policy MUST report the literal as a violation
- AND
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py`](../../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py)
  MUST remain exempt

#### Scenario: Config-layout covers collaboration artifact defaults

- GIVEN [`scripts/checks/check_config_layout.py`](../../../../../../scripts/checks/check_config_layout.py)
  scans tracked Python sources for governed artifact-path literals
- WHEN a non-default module hard-codes handoff, agentic, compliance, or maintenance artifact paths
- THEN the policy MUST report each literal family as a violation
- AND
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_artifact_defaults.py`](../../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_artifact_defaults.py)
  MUST remain exempt
