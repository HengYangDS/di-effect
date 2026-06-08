## MODIFIED Requirements

### Requirement: Hosted CI Heavy Lanes Are Path-Aware And Non-Serialized

Python quality and proof-lane command surfaces MUST route public tox-matrix guidance through the
registered command-plane surface while keeping package-owned tox execution internal to the
tox-matrix runtime.

#### Scenario: command-literal policy rejects public bare tox commands

- GIVEN active command guidance, root execution config, OpenSpec material, or skills mention the
  runtime tox matrix lane
- WHEN `di-effect repo check policy command-literals` runs
- THEN it MUST reject public bare `tox` command invocations, including Markdown command-table cells,
  as noncanonical command-plane entrypoints
- AND the package-owned tox-matrix runtime MAY call tox internally inside its Docker cell
  implementation
