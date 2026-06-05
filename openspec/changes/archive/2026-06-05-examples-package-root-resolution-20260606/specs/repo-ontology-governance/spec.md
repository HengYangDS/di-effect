## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories.

#### Scenario: examples root has semantic public topology

- GIVEN a maintainer inspects the tracked `examples/` tree
- WHEN examples are organized by subject
- THEN core contract examples MUST live under `examples/core/`
- AND pipeline DSL examples MUST live under `examples/pipeline_dsl/`
- AND data-platform examples MUST live under `examples/data_platform/`
- AND notebooks MUST live under the capability root they teach
- AND data-platform hot-path blueprints MUST remain under `examples/data_platform/`
- AND `examples/__init__.py` MUST remain declaration-only so tooling resolves repo-owned examples as
  a first-party package root before any external `examples` package

#### Scenario: examples root rejects second owner layers

- GIVEN tracked files are added or moved under `examples/`
- WHEN their paths are reviewed
- THEN top-level roots such as `learning/`, `solutions/`, `fixtures/`, or `production/` MUST NOT be
  introduced as owner surfaces
- AND support helpers MUST remain private to `examples/_runtime/` or the owning capability root
- AND data-platform support helpers MUST live under `examples/data_platform/_runtime/`

#### Scenario: examples root rejects runtime state

- GIVEN tracked files are added or moved under `examples/`
- WHEN their paths are reviewed
- THEN no tracked path MUST live under `examples/var/`
- AND generated runtime output MUST remain under root `var/`
- AND format-selection policy MUST NOT allowlist generated artifact prefixes beneath `examples/`

#### Scenario: examples navigation resolves public entrypoints through semantic leaves

- GIVEN a maintainer opens the tracked examples navigation surfaces
- WHEN `examples/index.md` lists lookup entries for public examples
- THEN the index MUST group entries by the semantic top-level examples subjects
- AND data-platform entries MUST resolve through the canonical `examples/data_platform/` leaves
- AND the index MUST NOT promote private `_...` helper paths as standalone example families
- AND the index MUST NOT represent generated runtime output under `examples/` as authored example
  truth
