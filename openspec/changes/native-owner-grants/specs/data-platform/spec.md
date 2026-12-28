# data-platform Delta

## ADDED Requirements

### Requirement: The policy list's team-scoped grants project to the native owners' team declarations

The kit MUST project a policy list's teams to a native team declaration for the Kubernetes,
OpenMetadata and DolphinDB owners from the policy list alone, with no native API call and no
runtime decision point. Each declaration MUST carry a native name from one team slug rule and
refuse an empty or over-long slug. Teams MUST be in sorted order; the gateway declaration stays
the policy list payload.

#### Scenario: Each team gets a Kubernetes namespace, an OpenMetadata team and a DolphinDB group

- GIVEN a policy list with two teams and their rules
- WHEN the three projections run
- THEN each MUST return one declaration per team in sorted team order named `di-team-<slug>`, the
  Kubernetes manifest MUST carry the team annotation, and the OpenMetadata team payload MUST carry
  the team as displayName and the Group team type
- Acceptance:
  tests/unit/di_effect_governance/test_native_owners.py::test_each_team_projects_to_a_kubernetes_namespace_openmetadata_team_and_dolphindb_group

#### Scenario: A DolphinDB group carries only the mapped privileges

- GIVEN a policy list whose team rules use read, write and other actions
- WHEN the DolphinDB projection runs
- THEN each read action MUST grant TABLE_READ and each write action TABLE_WRITE with the rule
  resource kept, and every other action MUST be listed as unmapped
- Acceptance:
  tests/unit/di_effect_governance/test_native_owners.py::test_dolphindb_groups_map_measured_privileges_and_list_unmapped_actions

#### Scenario: A team that cannot form a slug is refused and a collision stays visible

- GIVEN teams that reduce to an empty slug or to a slug longer than 22 characters, and two
  teams that reduce to the same slug
- WHEN a projection runs
- THEN the invalid teams MUST be refused and the colliding pair MUST both appear with the same
  native name
- Acceptance:
  tests/unit/di_effect_governance/test_native_owners.py::test_a_team_yielding_an_invalid_slug_is_refused_and_a_collision_stays_visible

#### Scenario: An empty policy list yields no declarations

- GIVEN a policy list with no rules
- WHEN the projections run
- THEN each MUST return no declaration
- Acceptance:
  tests/unit/di_effect_governance/test_native_owners.py::test_a_policy_list_without_rules_yields_no_declarations
