## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories, and the
topology contract MUST be enforced by executable changed-scope proof.

#### Scenario: examples root has semantic public topology

- GIVEN a maintainer inspects the tracked `examples/` tree
- WHEN examples are organized by subject
- THEN core contract examples MUST live under `examples/core/`
- AND pipeline DSL examples MUST live under `examples/pipeline_dsl/`
- AND data-platform examples MUST live under `examples/data_platform/`
- AND notebooks MUST live under the capability root they teach
- AND tracked notebooks MUST be cataloged as interactive references that stay outside workflow proof
  sweeps
- AND every cataloged notebook MUST declare a cataloged public Python example as its executable
  reference authority
- AND the executable reference authority MUST share the notebook subject and semantic leaf
- AND data-platform hot-path blueprints MUST remain under `examples/data_platform/`
- AND `examples/__init__.py` MUST remain declaration-only so tooling resolves repo-owned examples as
  a first-party package root before any external `examples` package
