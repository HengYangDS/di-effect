# Delta for data-platform

---

## MODIFIED Requirements

### Requirement: Capability Pack LTS Reference Surface Is Discoverable

Current data-platform capability-pack support MUST be discoverable through the shared transition
pack catalog before target backend or provider-platform claims are treated as current support.

#### Scenario: capability pack entries expose authoring contracts

- GIVEN the current LTS data pipeline, compiled orchestration, and orchestration projection pack
  builders exist
- WHEN capability packs are projected through catalog or readiness JSON
- THEN each capability pack MUST expose a capability-pack contract id
- AND the contract MUST name required profile fields, optional profile fields, supported modes,
  effect levels, repo-owned owner surfaces, entrypoint refs, proof ids, and evidence sink refs
- AND the contract MUST identify provider-neutral transition planning and local filesystem
  state/advice/proof/evidence closure as the current LTS runtime boundary

#### Scenario: capability profiles receive bounded local observe/advise evidence

- GIVEN a current LTS capability profile selects the data-pipeline, compiled-orchestration, or
  orchestration-projection pack
- WHEN it runs through `--effect-level apply --filesystem-runtime`
- THEN the produced workcell MUST include local state and advice refs alongside proof, evidence,
  Chronicle, and projection refs
- AND the profile MUST still classify provider execution, provider persistence, mutation, rollback,
  block mode, auto mode, and target data engines as downstream or unsupported current-LTS behavior
