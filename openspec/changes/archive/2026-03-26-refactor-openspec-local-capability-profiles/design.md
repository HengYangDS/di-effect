# Design: Refactor OpenSpec Local Capability Profiles

______________________________________________________________________

## Context

The current OpenSpec taxonomy layer is built around a central capability registry that
duplicates live capability metadata and enforces reciprocal boundary distinctions across
neighboring capabilities. That design has two structural issues:

1. It creates a second authoritative-looking surface far from the live owner path.
1. It scales poorly because every new capability increases matrix maintenance pressure.

At the same time, the repository already enforces the right core rule: the live owner is
the `openspec/specs/<capability>/spec.md` path. The redesign should therefore improve
locality instead of adding another level of abstraction.

The repository also already has a Docker-first OpenSpec runtime under `tools/agentic/`
and a host-side MCP smoke contract. The missing piece is not a new runtime stack but a
retained proof step that reuses the same smoke command inside the existing container.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make capability topology metadata local to each live capability owner.
- Preserve one live owner while improving MECE checks for dynamic routing.
- Keep historical normalization derived-only and independent from live ownership.
- Reuse the existing Docker-first agentic runtime for container MCP proof.
- Improve cross-project portability by reducing di-effect-specific central registry
  mechanics.

**Non-Goals:**

- Replace official OpenSpec CLI, schema, template, or archive semantics.
- Add a second owner layer below each capability.
- Encode every neighboring capability distinction as a maintained pairwise matrix.
- Introduce a remote OpenSpec MCP transport or service protocol.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate --changes`
  - `openspec validate --specs`
  - `openspec archive`

- Repo-local extensions retained:

  - `capability.toml` as capability-local support metadata beside live specs
  - repo-local checks for capability profile completeness, tuple uniqueness, alias
    extraction, facet validation, and taxonomy overview synchronization
  - history normalization policy for archived labels and facet drift
  - full-chain drill and retained evidence generation

- Rejected parallel workflow:

  - keeping a large central capability registry as canonical truth was rejected because
    it duplicates live owners, encourages drift, and grows maintenance cost faster than
    the taxonomy itself.

______________________________________________________________________

## Decisions

- Decision: Capability metadata moves beside the live owner.
  Rationale: `openspec/specs/<capability>/capability.toml` keeps supporting metadata in
  the same directory as the normative spec without making the profile a second owner.
- Decision: MECE validation is based on stable tuples, not reciprocal pair matrices.
  Rationale: the topology only needs one unique owner tuple
  `family + owner_object + primary_invariant`; exhaustive reciprocal boundary rules are a
  maintenance burden, not a first-principles requirement.
- Decision: Routing guidance remains capability-local.
  Rationale: each capability publishes one routing question and optional aliases or facet
  hints; maintainers narrow by family and confirm by the owner tuple instead of reading a
  global adjacency matrix.
- Decision: Historical normalization stays in a separate policy file.
  Rationale: archived route interpretation is derived evidence. It should not be coupled
  to the live owner metadata model.
- Decision: Container MCP proof reuses `tools/agentic`.
  Rationale: the repository already provides a Docker-first OpenSpec runtime. Reusing the
  tracked compose service is simpler, more portable, and less error-prone than inventing
  a new container proof mechanism.
- Decision: Backward-compatible entrypoints remain temporarily.
  Rationale: keeping thin compatibility shims for registry imports and check commands
  avoids unnecessary breakage while the canonical docs and validation move to the new
  profile model.

______________________________________________________________________

## Risks / Trade-offs

- Risk: Distributed profile files can be missed when adding a new capability.
  Mitigation: add validation that every live `spec.md` has exactly one sibling
  `capability.toml`.
- Risk: Removing reciprocal boundary rules may reduce immediate disambiguation.
  Mitigation: require a routing question, unique owner tuple, and generated family-first
  decision guide so maintainers still have lightweight routing help without a full matrix.
- Risk: Container MCP proof can fail on machines without Docker.
  Mitigation: keep the host smoke proof authoritative for normal validation, and record a
  distinct container-proof status in the retained drill rather than silently faking
  success.
- Risk: Compatibility shims could linger and confuse maintainers.
  Mitigation: switch docs, checks, and reports to the new capability-profile language in
  the same change so old entrypoints remain transitional only.

______________________________________________________________________

## Migration Plan

- Create capability-local profiles for every live capability by splitting current
  registry metadata into `openspec/specs/<capability>/capability.toml`.
- Replace central registry loading with a capability-profile aggregator and optional
  compatibility re-export.
- Update taxonomy overview generation, routing signals, validation checks, and history
  normalization to read capability-local profiles.
- Update live specs and OpenSpec docs to describe the new topology model.
- Add a reusable container MCP smoke step to the retained full-chain drill using the
  existing agentic compose stack.
- Run focused checks, full-chain drill, and targeted tests; then update task state.

______________________________________________________________________

## Open Questions

- Whether the compatibility shims should be removed in the next follow-up change or after
  one release cycle.
- Whether family descriptions should remain generated from capability-local profiles only
  or move into a tiny shared family-definition file if more projects reuse the pattern.
