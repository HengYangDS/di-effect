## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories.

#### Scenario: examples workflow inventory owns executable proof selection

- GIVEN a maintainer changes public Python examples or example workflow sweep selection
- WHEN `di-effect repo workflow examples` or `di-effect repo workflow data-platform examples`
  resolves executable examples
- THEN the workflow selection MUST come from one package-owned examples catalog
- AND that catalog MUST store each public Python example as one structured record with path,
  top-level subject, semantic leaf, proof kind, workflow-lane flags, e2e opt-in status, and support
  boundary
- AND `examples/index.md` MUST remain the human lookup projection over cataloged public Python
  entrypoints
- AND the index projection MUST include every cataloged public Python entrypoint
- AND default sweep entries, data-platform workflow entries, spec-source entries, and opt-in e2e
  entries MUST remain distinguishable in that catalog
- AND cataloged public Python paths MUST be classified as payload runners, exit-code runners, or
  spec sources through that structured record rather than through parallel hand-maintained
  inventories
