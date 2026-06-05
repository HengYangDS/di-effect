## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
and MUST reject top-level roots that are only audience, lifecycle, packaging, helper, or
artifact-state axes.

#### Scenario: examples content exposes current proof boundaries without changing owners

- GIVEN a maintainer opens `examples/README.md`, `examples/index.md`, or `examples/reference.md`
- WHEN those surfaces describe current examples support
- THEN they MUST preserve the semantic top-level subjects `core`, `pipeline_dsl`, and
  `data_platform`
- AND they MUST point runtime output to repository root `var/` rather than `examples/var/`
- AND they MUST describe private `_...` helper paths as implementation support rather than
  standalone example families
- AND they MUST route current support lookup through repo-owned commands and proof boundaries rather
  than through solution, production, fixture, or learning-stage owner layers
- AND public example code names and test stories MUST follow the same semantic subject boundaries
  rather than retaining obsolete posture or lifecycle labels
