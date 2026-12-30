# data-platform Delta

## ADDED Requirements

### Requirement: Zitadel configuration is applied through the Management and Actions v2 APIs

The kit MUST apply a Zitadel configuration declaration — team Organizations, a project, an
OIDC app, an Actions v2 target and an execution — through the Zitadel HTTP APIs: it MUST look
up each named resource by exact name and create it only when missing, set the execution on
every application, refuse an invalid declaration before any request and raise `RuntimeError`
on an unexpected answer.

#### Scenario: A first application creates and a repeat finds the resources

- GIVEN a client over a mock transport whose searches are empty on the first application and
  return the created ids on the second, and a valid declaration
- WHEN the configuration is applied twice
- THEN the first application MUST create the organization, project, app and target and set the
  execution with the target id, the second MUST create nothing and report all four as existing,
  and the execution MUST be set on both runs
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_configuration.py::test_first_application_creates_and_a_repeat_finds_the_resources

#### Scenario: An invalid declaration is refused before any request

- GIVEN declarations with a blank organization name, a non-http endpoint, an empty redirect
  URI and an execution target that differs from the declared target
- WHEN each is applied
- THEN each MUST raise `ValueError` with no request sent
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_configuration.py::test_an_invalid_declaration_is_refused_before_any_request

#### Scenario: An unexpected answer raises RuntimeError

- GIVEN a mock transport whose search or create answers with a server error status
- WHEN the configuration is applied
- THEN the call MUST raise `RuntimeError` naming the step and status
- Acceptance:
  tests/unit/di_effect_governance/test_zitadel_configuration.py::test_an_unexpected_answer_raises_runtime_error
