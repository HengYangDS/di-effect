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
- AND the contract MUST identify provider-neutral transition planning and local filesystem closure
  as the current LTS runtime boundary

#### Scenario: current contracts keep target systems downstream

- GIVEN a capability pack contract is emitted for current LTS support
- WHEN a caller inspects downstream boundaries
- THEN provider execution, provider persistence, target data engines, target schedulers, metadata
  portals, lineage systems, and model registries MUST remain downstream boundaries
- AND the contract MUST NOT claim those downstream systems as current support without tracked
  adapters and proof lanes
