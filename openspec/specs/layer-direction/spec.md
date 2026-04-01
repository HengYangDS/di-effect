# Layer Direction Specification

---

## Purpose

Static layer direction and allowed dependency edges.

---

## Requirements

### Requirement: Layer Terminology Stays Core-Semantic

The system MUST reserve `layer` terminology for accepted semantic layers inside `di-effect-core`
and MUST validate repository-wide static imports through typed source and target contracts rather
than through one package-tier ladder.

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

- GIVEN a file under [`tests/`](../../../tests/), [`examples/`](../../../examples/),
  [`scripts/`](../../../scripts/README.md), or [`tools/`](../../../tools/README.md) imports an
  internal package
- WHEN repository policy evaluates that import
- THEN the source MUST resolve through a typed source scope bound to RepoOS asset kind and surface
  role metadata
- AND the allowed targets MUST come from an explicitly authored import-boundary contract rather
  than from a global layer ladder

### Requirement: Compatibility Wrapper Surfaces Preserve Stable Exports

Repo-local compatibility wrappers and legacy module surfaces MUST continue to expose compatibility
names that governed callers and proofs still import after helper ownership narrows behind deeper
modules.

#### Scenario: runtime wrappers keep stable compatibility names after helper refactors

- GIVEN repo-local callers import `scripts.run.run_policy`,
  `di_effect_tooling.mcp.runtime.clients`, or `di_effect_stdlib.logging.core`
- WHEN helper ownership narrows behind lint, config, or typing modules
- THEN those wrapper surfaces MUST continue to expose the compatibility names that governed callers
  and proofs still target
- AND the re-exported names MUST preserve environment override constants and typing fallbacks needed
  by the supported runtime surfaces
