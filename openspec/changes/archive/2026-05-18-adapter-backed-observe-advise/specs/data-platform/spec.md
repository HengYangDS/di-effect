# Delta for data-platform

---

## MODIFIED Requirements

### Requirement: Capability Pack LTS Reference Surface Is Discoverable

Current data-platform capability-pack support MUST be discoverable through the shared transition
pack catalog before target backend or provider-platform claims are treated as current support.

#### Scenario: capability profiles receive bounded local observe/advise evidence

- GIVEN a current LTS capability profile selects the data-pipeline, compiled-orchestration, or
  orchestration-projection pack
- WHEN it runs through `--effect-level advise --filesystem-runtime`
- THEN the produced workcell MUST include local state and advice refs alongside local evidence,
  Chronicle, projection, and optional proof refs
- AND the profile MUST still classify provider execution, provider persistence, mutation, rollback,
  block mode, auto mode, and target data engines as downstream or unsupported current-LTS behavior

#### Scenario: capability profiles receive bounded local apply evidence

- GIVEN a current LTS capability profile selects the data-pipeline, compiled-orchestration, or
  orchestration-projection pack
- WHEN it runs through `--effect-level apply --filesystem-runtime`
- THEN the produced workcell MUST include local state and advice refs alongside proof, evidence,
  Chronicle, and projection refs
- AND the profile MUST still classify provider execution, provider persistence, mutation, rollback,
  block mode, auto mode, and target data engines as downstream or unsupported current-LTS behavior
