## ADDED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
and MUST reject top-level roots that are only audience, lifecycle, packaging, helper, or
artifact-state axes.

#### Scenario: examples root has semantic public topology

- GIVEN a maintainer inspects the tracked `examples/` tree
- WHEN top-level public directories are listed
- THEN core contract examples MUST live under `examples/core/`
- AND pipeline DSL examples MUST live under `examples/pipeline_dsl/`
- AND data-platform examples MUST live under `examples/data_platform/`
- AND notebooks MUST live under the capability root they teach
- AND data-platform hot-path blueprints MUST remain under `examples/data_platform/`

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
