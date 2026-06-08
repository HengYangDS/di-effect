## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories, and the
topology contract MUST be enforced by executable changed-scope proof.

#### Scenario: cataloged notebook code cells stay static Python

- GIVEN a maintainer edits a cataloged interactive notebook under `examples/`
- WHEN examples catalog governance inspects notebook code cells
- THEN each code cell MUST parse as Python source without executing the notebook
- AND notebook code cells MUST NOT use frontend-only magic or shell command prefixes
- AND the proof MUST use the repository JSON loading boundary for notebook documents
