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
- AND tracked notebooks MUST be cataloged as interactive references that stay outside workflow proof
  sweeps
- AND data-platform hot-path blueprints MUST remain under `examples/data_platform/`
- AND `examples/__init__.py` MUST remain declaration-only so tooling resolves repo-owned examples as
  a first-party package root before any external `examples` package

#### Scenario: public examples use current subject and proof wording

- GIVEN a maintainer edits public Python examples, interactive notebooks, or private support code
  that emits public example output
- WHEN example source, module docstrings, notebook text, console section titles, or test stories
  describe the example
- THEN they MUST use current semantic subject names and proof boundaries
- AND cataloged public Python examples MUST declare responsibility, usage, and boundary in the
  module docstring
- AND public examples with a `main()` entrypoint MUST return a deterministic payload or explicit
  process exit code
- AND tracked notebooks MUST remain output-free interactive references with current runtime-boundary
  wording
- AND they MUST NOT retain obsolete architecture, contract-layer, solution-layer, learning-stage,
  production-posture, platform-posture, proof-of-concept, fluent-API, or target-backend labels as
  public example identity
