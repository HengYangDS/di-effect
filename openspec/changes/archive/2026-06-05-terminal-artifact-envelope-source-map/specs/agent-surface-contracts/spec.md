# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Terminal Artifact Envelopes Carry Bounded Agent Context

Terminal agent-facing artifacts MUST publish a bounded artifact envelope and source map before they
are used as handoff, proof, or framework-admission context.

#### Scenario: terminal artifact envelope preserves refs without payload expansion

- GIVEN a terminal implementation slice publishes a workcell, handoff packet, framework membrane
  packet, native hot-path proof pack, carrier publication, or semantic graph projection
- WHEN the slice exposes that artifact for agent or proof consumption
- THEN the artifact MUST include a repo-owned envelope id, artifact kind, owner refs, subject refs,
  source refs, derived artifact refs, proof refs, evidence refs, Chronicle refs, and token-budget
  note
- AND the envelope MUST include a source map that links source refs to derived refs
- AND the envelope MUST NOT embed large logs, generated provider payloads, row samples, array
  chunks,
  or hidden provider session state as semantic context

#### Scenario: terminal artifact envelope remains provider-neutral

- GIVEN a subsequent implementation slice lowers an envelope into Pants, Dagger, Rust, Arrow, Parquet,
  Zarr, Icechunk, SeaTunnel, DolphinDB, or another target-design provider
- WHEN the provider payload is generated
- THEN the provider payload MUST remain recoverable from repo-owned source refs, source-map refs,
  contracts, proof refs, evidence refs, and Chronicle refs
- AND the provider payload MUST NOT become semantic authority
