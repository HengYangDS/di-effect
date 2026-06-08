## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories, and the
topology contract MUST be enforced by executable changed-scope proof.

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
- AND tests that inspect notebook JSON files MUST use the repository JSON boundary helpers rather
  than direct text reads and ad hoc JSON parsing
- AND interactive notebooks MUST use the same canonical public imports as the Python examples for
  the subject they teach
- AND interactive notebooks MUST NOT inspect private implementation state to prove public behavior
- AND notebook source checks MUST reject stale local install hints in cataloged notebooks
- AND the first dependency injection notebook MUST preserve missing-registration,
  annotation-mismatch, and circular-dependency troubleshooting order
- AND they MUST NOT retain obsolete architecture, contract-layer, solution-layer, learning-stage,
  production-posture, platform-posture, proof-of-concept, fluent-API, or target-backend labels as
  public example identity
