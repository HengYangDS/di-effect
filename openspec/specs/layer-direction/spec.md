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
- THEN the rule MUST use the accepted Layer 0-4 semantic model from the current core contracts, with choice rationale in DR-0002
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

### Requirement: Governed Runtime Capabilities Use Canonical Owners Directly

Layer-direction governance MUST keep removed compatibility namespaces absent from active package
sources, public imports, and README examples while routing runtime ownership to Python stdlib,
direct third-party dependencies, or concrete `di_effect_*` package modules.

#### Scenario: governed surface reuses the canonical owner directly

- GIVEN a governed runtime capability is owned by a concrete module such as
  `di_effect_core.runtime.maps.backend`, or by the standard library such as `asyncio.to_thread`,
  which runs a synchronous provider of the asynchronous injector in a worker thread
- WHEN another governed package, script, tool, or example surface needs that capability
- THEN it MUST call the canonical owner surface directly
- AND it MUST NOT add a second shared passthrough wrapper that only forwards parameters unchanged

#### Scenario: governed package metadata declares direct dependencies

- GIVEN a governed package imports a third-party runtime dependency directly
- WHEN package dependency proof evaluates package metadata
- THEN that package MUST declare the raw provider dependency directly
- AND no retired forwarding package MAY own the dependency on its behalf

#### Scenario: same-module wrapper chains still resolve to the canonical authority

- GIVEN one repo-local module defines a passthrough wrapper that calls another wrapper in the same
  module
- AND the chain ultimately resolves to a governed canonical runtime authority
- WHEN repository validation evaluates that module
- THEN each wrapper in the chain MUST be treated as targeting the same canonical authority
- AND any retained alias in that chain MUST remain explicit in the tracked exception allowlist

#### Scenario: removed compatibility namespaces remain absent

- GIVEN Python 3.12 is the runtime floor
- WHEN maintainers add package sources, public imports, or README examples
- THEN removed compatibility namespaces MUST remain absent
- AND runtime ownership MUST stay with Python stdlib, direct third-party dependencies, or concrete
  `di_effect_*` package modules
