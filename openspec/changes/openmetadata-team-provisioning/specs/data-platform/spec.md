# data-platform Delta

## ADDED Requirements

### Requirement: The projected OpenMetadata teams are applied through the OpenMetadata API

The kit MUST apply the projected OpenMetadata team payloads through the server's team endpoint:
PUT each payload to `/v1/teams` and report the created teams and the existing teams. It MUST
refuse a payload whose name, display name or team type is outside its safe set before sending
any request.

#### Scenario: Teams are created and a re-run reports them as existing

- GIVEN two projected team payloads from a policy list and a client where the first PUT of
  each team answers 201 and the second answers 200
- WHEN the payloads are applied twice
- THEN the first run MUST report both teams as created, the second MUST report both as
  existing, and each run MUST PUT each team once
- Acceptance:
  tests/unit/di_effect_governance/test_openmetadata_provisioning.py::test_teams_are_created_and_a_rerun_reports_them_as_existing

#### Scenario: An unsafe payload is refused before any request

- GIVEN a payload with a space in the name, an empty display name and a team type other than
  `Group`
- WHEN the payloads are applied
- THEN each MUST raise `ValueError` with no request sent
- Acceptance:
  tests/unit/di_effect_governance/test_openmetadata_provisioning.py::test_an_unsafe_payload_is_refused_before_any_request
