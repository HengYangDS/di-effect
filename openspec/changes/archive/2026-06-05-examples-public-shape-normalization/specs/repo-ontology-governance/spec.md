# Delta for repo-ontology-governance

---

## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories.

#### Scenario: public examples use current subject and proof wording

- GIVEN a maintainer edits public Python examples or private support code that emits public example
  output
- WHEN example source, module docstrings, console section titles, or test stories describe the
  example
- THEN they MUST use current semantic subject names and proof boundaries
- AND they MUST NOT retain obsolete architecture, contract-layer, solution-layer, learning-stage,
  production-posture, platform-posture, proof-of-concept, or fluent-API labels as public example
  identity
- AND normalized public examples MUST declare responsibility, usage, and boundary in the module
  docstring before being treated as shape-complete
