# data-platform Delta

## ADDED Requirements

### Requirement: The projected DolphinDB groups and grants are applied through the DolphinDB API

The kit MUST apply the projected DolphinDB team declarations through a script runner: create
each group whose name is not in `getGroupList()`, re-issue every mapped privilege `grant`, and
report the created groups, the existing groups, the grants issued and the unmapped actions. It
MUST refuse a group name, resource or privilege outside its safe literal set before running any
script.

#### Scenario: Missing groups are created and every grant is re-issued idempotently

- GIVEN two projected team groups, one already present on the server, from a policy list with
  mapped and unmapped actions
- WHEN the declarations are applied twice through a runner
- THEN the first run MUST create only the missing group and issue every grant once, the
  second run MUST create nothing and issue the same grants, and the result MUST report the
  existing group and the unmapped actions
- Acceptance:
  tests/unit/di_effect_governance/test_native_provisioning.py::test_missing_groups_are_created_and_every_grant_is_reissued_idempotently

#### Scenario: An unsafe literal is refused before any script runs

- GIVEN a group name with a quote, a resource with a space and a privilege outside the mapped
  set
- WHEN the declarations are applied
- THEN each MUST raise `ValueError` with the runner called no time
- Acceptance:
  tests/unit/di_effect_governance/test_native_provisioning.py::test_an_unsafe_literal_is_refused_before_any_script_runs
