## MODIFIED Requirements

### Requirement: Hosted CI Heavy Lanes Are Path-Aware And Non-Serialized

Hosted CI proof lanes MUST preserve an always-on safety floor while allowing heavyweight lanes to
avoid unrelated startup work and artificial policy-stage serialization.

#### Scenario: rollout runtime tox matrix uses the command plane

- GIVEN autonomy full-rollout command projection includes the runtime tox matrix lane
- WHEN it builds the executable command row for that lane
- THEN the row MUST use the registered `di-effect test tox-matrix` command-plane surface
- AND rollout automation MUST NOT call bare `tox` as a second matrix entrypoint
