# Design: terminal-artifact-envelope-source-map

---

## Boundary

This change adds a small contract layer, not a runtime system. `ArtifactEnvelope` records the
bounded refs that an agent, proof gate, or provider membrane needs to consume an artifact without
searching the whole repository. `ArtifactSourceMap` records how source refs lower into derived refs.

The owner surface is `di_effect_contracts.repo.artifacts.envelopes` because the envelope must be
shared by system-rail and capability-rail surfaces. Transition workcells remain transition-specific
projections and can adopt the generic envelope in follow-up slices.

---

## Decisions

- Keep the contract immutable and mapping-friendly with `attrs` records, matching existing
  `di-effect-contracts` runtime contracts.
- Keep `source_map` inside each envelope so source coverage travels with the artifact instead of
  depending on a separate registry.
- Require owner refs, subject refs, source refs, derived refs, proof refs, evidence refs, Chronicle
  refs, and a token-budget note when validating terminal envelopes.
- Provide summary lines that count refs rather than embedding payload bodies, logs, or row samples.
- Keep validation pure and IO-free; proof commands or provider adapters can consume the contract in
  follow-up slices.

---

## Rejected Options

- **Put this under transition runtime**: rejected because terminal artifacts also cover framework
  membrane, native hot-path, carrier, and data-platform proofs.
- **Generate a schema registry now**: rejected because this slice needs the portable contract first;
  a generated registry can follow once envelope adoption starts.
- **Store provider-native payloads in the envelope**: rejected because provider payloads are lower
  artifacts, not semantic truth.

---

## Proof Strategy

- Unit tests prove normalization, deterministic IDs, source-map projection, validation, and compact
  summary behavior.
- OpenSpec validation proves the capability delta is well-formed.
- Change-completeness validation proves repo-local routing metadata and task status stay valid.
