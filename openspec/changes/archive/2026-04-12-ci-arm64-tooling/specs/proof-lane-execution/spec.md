# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Hosted GitLab Arm64 Proof Lanes Bootstrap Repo-Local Tooling

Hosted GitLab proof lanes that run on clean arm64 Linux runners MUST bootstrap the repo-local
tooling they depend on through tracked repository surfaces instead of assuming preinstalled x64
assets or preexisting global binaries.

#### Scenario: hosted GitLab precommit lane installs arm64-compatible Taplo through tracked bootstrap

- GIVEN a hosted GitLab `precommit` job runs on a clean arm64 Linux runner
- WHEN the lane prepares Taplo-backed hooks and other repo-local proof tools
- THEN it MUST install runner-compatible binaries into the tracked repo-local tool paths consumed by
  the hooks
- AND it MUST NOT depend on x64-only release asset names or preexisting global Taplo binaries

#### Scenario: generated GitLab pipeline preserves the tracked arm64 bootstrap contract

- GIVEN `.config/ci/gitlab-ci.yml.template` changes hosted arm64 proof bootstrap commands
- WHEN the generated `.gitlab-ci.yml` is refreshed from the tracked template
- THEN the generated pipeline MUST preserve the same repo-local bootstrap contract for the hosted
  proof lanes
- AND hosted proof execution MUST remain reproducible from repository state alone

### Requirement: Hosted Policy Proof Treats Optional Runtime Artifacts As Empty-State Inputs

Hosted policy proof on clean runners MUST treat default runtime-only repo ontology and handoff
recovery artifacts as optional empty-state inputs when their upstream runtime sources do not exist,
while still failing when populated source state produces missing or stale generated outputs.

#### Scenario: clean runner skips missing default repo ontology artifact when runtime source is absent

- GIVEN the hosted policy lane evaluates repo ontology proof on a clean checkout
- AND no runtime repo ontology source snapshot exists for the default compiled-view input
- WHEN the checker validates the compiled repo ontology view
- THEN a missing default runtime artifact MUST be treated as empty-state input
- AND the proof lane MUST NOT fail only because that default artifact is absent

#### Scenario: clean runner skips missing handoff recovery contract when no batches exist

- GIVEN no handoff batches exist under the tracked handoff root
- WHEN the hosted policy lane validates the default handoff recovery contract location
- THEN a missing default recovery contract MUST be treated as empty-state input
- AND the proof lane MUST NOT fail only because no contract has been generated yet

#### Scenario: populated runtime state still requires synchronized generated outputs

- GIVEN repo ontology source inputs or handoff batches exist under their tracked runtime roots
- WHEN the hosted policy lane validates the corresponding generated default outputs
- THEN the proof lane MUST fail if the generated artifact is missing or inconsistent with the live
  runtime state
- AND the empty-state allowance MUST NOT weaken populated-state drift detection
