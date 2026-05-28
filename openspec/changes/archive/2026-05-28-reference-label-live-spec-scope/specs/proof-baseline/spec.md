# Delta for Proof Baseline

---

## MODIFIED Requirements

### Requirement: Artifact Path Defaults Use Shared Repository Contracts

Governed autonomy and opportunity workflows MUST use shared artifact-path defaults instead of ad hoc
tracked literals.

#### Scenario: Policy inspects a migrated script

- GIVEN a script covered by the artifact-path defaults policy
- WHEN the policy gate scans its tracked defaults
- THEN the script MUST resolve artifact paths through the shared defaults contract
- AND tracked `var/artifacts/...` literals are reported as violations

#### Scenario: Config-layout covers OpenSpec artifact defaults

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py`
  ([implementation][ref-1]) scans tracked Python sources for governed artifact-path literals
- WHEN a non-default module hard-codes an OpenSpec path under `var/artifacts/openspec/`
- THEN the policy MUST report the literal as a violation
- AND `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py`
  ([contract][ref-2]) MUST remain exempt

#### Scenario: Config-layout covers collaboration artifact defaults

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py`
  ([implementation][ref-3]) scans tracked Python sources for governed artifact-path literals
- WHEN a non-default module hard-codes handoff, agentic, compliance, or maintenance artifact paths
- THEN the policy MUST report each literal family as a violation
- AND `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py`
  ([contract][ref-4]) MUST remain exempt

### Requirement: Config-Layout Artifact Default Governance Keeps Regression Coverage

The proof baseline MUST keep targeted regression coverage for the live config-layout artifact
default policies that govern OpenSpec and collaboration artifact families.

#### Scenario: targeted proof covers governed OpenSpec and collaboration artifact families

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py`
  ([implementation][ref-6]) governs OpenSpec, handoff, agentic, compliance, and maintenance artifact
  literals through shared defaults modules
- WHEN the targeted config-layout proof suite runs
- THEN the suite MUST assert literal violations for non-default modules in each governed artifact
  family
- AND the suite MUST exempt
  `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py` ([contract][ref-7])
- AND the suite MUST exempt
  `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py` ([contract][ref-8])

[ref-1]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py
[ref-2]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py
[ref-3]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py
[ref-4]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py
[ref-6]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py
[ref-7]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py
[ref-8]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py
