# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Terminal Artifact Envelopes Carry Bounded Agent Context

Terminal agent-facing artifacts MUST publish a bounded artifact envelope and source map before they
are used as handoff, proof, or framework-admission context.

#### Scenario: native hot-path proof pack carries bounded evidence refs

- GIVEN a terminal native hot-path proof pack records local PoC evidence, carrier decisions,
  benchmark observations, and a publication-contract boundary
- WHEN the proof pack is exposed for agent or proof consumption
- THEN it MUST include a terminal artifact envelope with owner refs, subject refs, artifact refs,
  proof refs, evidence refs, Chronicle refs, source refs, derived refs, and a token-budget note
- AND the envelope MUST identify local PoC evidence as bounded refs rather than embedded JSON,
  benchmark logs, row samples, array chunks, provider payloads, or hidden provider session state
- AND the proof pack MUST remain provider-neutral when a separate implementation slice lowers it
  into Rust, Arrow, Zarr, Icechunk, Pants, Dagger, or another target-design provider
