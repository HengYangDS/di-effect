# Delta for data-platform

---

## ADDED Requirements

### Requirement: Capability Pack LTS Reference Surface Is Discoverable

Current data-platform capability-pack support MUST be discoverable through the shared transition
pack catalog before target backend or provider-platform claims are treated as current support.

#### Scenario: data and orchestration packs appear as capability packs

- GIVEN the current LTS data pipeline, compiled orchestration, and orchestration projection pack
  builders exist
- WHEN the transition pack catalog is filtered to the capability rail
- THEN it MUST include the current data pipeline capability pack
- AND it MUST include compiled orchestration and orchestration projection capability packs
- AND those entries MUST identify repo-owned contracts, owner surfaces, and entrypoint refs before
  any external provider runtime is treated as an owner

#### Scenario: target backends stay outside current pack discovery

- GIVEN extraction corpus material names future target roles such as P312, Pants, Dagger, SeaTunnel,
  OpenMetadata, DolphinDB, or other backend centers
- WHEN current LTS transition packs are listed
- THEN those target roles MUST NOT appear as current-active pack support unless tracked code and
  proof lanes implement them on the current line
