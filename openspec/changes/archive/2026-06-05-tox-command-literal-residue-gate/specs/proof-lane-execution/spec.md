## MODIFIED Requirements

### Requirement: Hosted CI Heavy Lanes Are Path-Aware And Non-Serialized

Hosted CI proof lanes MUST preserve an always-on safety floor while allowing heavyweight lanes to
avoid unrelated startup work and artificial policy-stage serialization.

#### Scenario: command-literal policy rejects public bare tox commands

- GIVEN active command guidance, root execution config, OpenSpec material, or skills mention the
  runtime tox matrix lane
- WHEN `di-effect repo check policy command-literals` runs
- THEN it MUST reject bare `tox` command invocations as noncanonical command-plane entrypoints
- AND the package-owned tox-matrix runtime MAY call tox internally inside its Docker cell
  implementation
