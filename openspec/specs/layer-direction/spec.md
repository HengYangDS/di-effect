# Layer Direction Specification

---

## Purpose

Static layer direction and allowed dependency edges.

---

## Requirements

### Requirement: Layer Terminology Stays Core-Semantic

The system MUST reserve `layer` terminology for accepted semantic layers inside `di-effect-core` and
MUST validate repository-wide static imports through typed source and target contracts rather than
through one package-tier ladder.

#### Scenario: Core semantic layers remain explicit

- GIVEN a dependency rule inside `di-effect-core`
- WHEN maintainers evaluate layer direction
- THEN the rule MUST use the accepted Layer 0-4 semantic model from ADR-002
- AND repo-wide package or tool surfaces MUST NOT redefine those semantic layers

#### Scenario: Package import direction uses assembly contracts

- GIVEN one package assembly imports another internal package assembly
- WHEN repository policy evaluates the static import edge
- THEN the edge MUST resolve through declared package metadata plus the canonical assembly
  dependency contracts
- AND the repository MUST NOT require a second package-tier matrix to justify that edge

#### Scenario: Assembly-internal import direction uses module dependency contracts

- GIVEN one Python module inside a governed package assembly imports another module from the same
  assembly
- WHEN repository policy evaluates that static import edge
- THEN the source and target MUST resolve through typed RepoOS `Module` identities plus the owning
  assembly identity
- AND the allowed edge MUST come from an explicitly authored module dependency contract rather than
  from directory folklore alone

#### Scenario: Non-package import direction uses typed source scopes

- GIVEN a file under [`tests/`](../../../tests/), [`examples/`](../../../examples/), package-owned
  command-plane sources, or [`tools/`](../../../tools/README.md) imports an internal package
- WHEN repository policy evaluates that import
- THEN the source MUST resolve through a typed source scope bound to RepoOS asset kind and surface
  role metadata
- AND the allowed targets MUST come from an explicitly authored import-boundary contract rather than
  from a global layer ladder

### Requirement: Compatibility Wrapper Surfaces Preserve Stable Exports

Repo-local compatibility wrappers and deprecated module surfaces MUST continue to expose
compatibility names that governed callers still import, and command-plane surfaces MUST continue to
expose the tracked root CLI entrypoints, after helper ownership narrows behind deeper modules.

#### Scenario: runtime wrappers keep stable compatibility names after helper refactors

- GIVEN repo-local callers invoke `di-effect policy run`, or import
  `di_effect_tooling.mcp.runtime.host.clients` and `di_effect_stdlib.logging.core`
- WHEN helper ownership narrows behind lint, config, or typing modules
- THEN those wrapper surfaces MUST continue to expose the compatibility names that governed callers
  and proofs still target
- AND the re-exported names MUST preserve environment override constants and typing fallbacks needed
  by the supported runtime surfaces

### Requirement: Governed Compatibility Capabilities Use One Canonical Authority

Governed compatibility capabilities MUST bind to one canonical authority and MUST call that owner
surface directly instead of introducing second shared passthrough wrappers.

#### Scenario: governed surface reuses the canonical owner directly

- GIVEN a governed compatibility capability is registered to a canonical owner such as
  `di_effect_foundation.packaging.metadata.entry_points` or
  `di_effect_core.concurrency.asyncio.to_thread`
- WHEN another governed package, script, tool, or example surface needs that capability
- THEN it MUST call the canonical owner surface directly
- AND it MUST NOT add a second shared passthrough wrapper that only forwards parameters unchanged

#### Scenario: governed package metadata reuses the canonical owner package

- GIVEN the tracked compatibility-authority policy assigns raw provider dependencies for one
  governed compatibility capability to its canonical owner package
- WHEN another governed package declares Python dependencies for that capability
- THEN it MUST depend on the canonical owner package instead of the raw provider dependency directly
- AND only the authority owner package MAY declare that raw provider dependency in governed package
  metadata

#### Scenario: same-module wrapper chains still resolve to the canonical authority

- GIVEN one repo-local module defines a passthrough wrapper that calls another wrapper in the same
  module
- AND the chain ultimately resolves to a governed canonical compatibility authority
- WHEN repository validation evaluates that module
- THEN each wrapper in the chain MUST be treated as targeting the same canonical authority
- AND any retained alias in that chain MUST remain explicit in the tracked exception allowlist

#### Scenario: explicit exception kinds remain tracked and single-valued

- GIVEN a governed compatibility capability is classified as `stdlib_same_name` or `local_shim` in
  the tracked policy
- WHEN maintainers evaluate helper ownership for that capability
- THEN the tracked authority policy MUST classify it as `stdlib_same_name` or `local_shim`
- AND the capability MUST still resolve to exactly one canonical owner contract

#### Scenario: compat package README mirrors the portability authority

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares canonical modules under
  the `di_effect_foundation` namespace
- WHEN maintainers update the human-readable canonical module list in
  `packages/di-effect-foundation/README.md`
- THEN the README list MUST mirror the tracked portability authority policy
- AND the README MUST NOT introduce compatibility modules, aliases, or package-root exports that are
  absent from the tracked policy
