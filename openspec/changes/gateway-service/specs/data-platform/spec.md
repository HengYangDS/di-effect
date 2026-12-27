# data-platform Delta

## ADDED Requirements

### Requirement: The kit provides a runnable gateway service that serves the gateway edge over HTTP

The kit MUST provide a gateway service object and a module entry point that load a JSON policy
list file, build the gateway edge from the given issuer, audience and policy list, and serve it
on a standard library WSGI server. It MUST print the listening URL before serving and MUST
refuse an invalid host, port or policy payload. The policy list payload MUST round-trip its
model and refuse unknown keys and wrong types.

#### Scenario: A policy list round-trips through its payload

- GIVEN a policy list and payloads with an unknown key or a wrong type
- WHEN each payload is loaded
- THEN the valid payload MUST rebuild the policy list and each bad payload MUST raise
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_a_policy_list_round_trips_through_its_payload_and_refuses_bad_payloads

#### Scenario: The service answers HTTP requests over a bound socket

- GIVEN a running provider stub, a policy list file and a service built from the parsed flags
- WHEN a client sends a bearer-token request and an unauthenticated request to the bound server
- THEN the token request MUST return 200 with the visible tables and the unauthenticated
  request MUST return 401
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_the_service_serves_http_requests_on_a_real_socket

#### Scenario: The module entry point runs as a process

- GIVEN the gateway service module started as a subprocess with port 0 and a policy list file
- WHEN the process prints its listening URL and a client sends a bearer-token request
- THEN the request MUST return 200 with the visible tables
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_the_module_entrypoint_runs_as_a_process_and_answers_over_http

#### Scenario: Invalid service configuration is refused

- GIVEN a policy file with an unknown key, a non-object policy file, or an invalid host or port
- WHEN the service is built or constructed
- THEN each MUST raise
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_invalid_service_configuration_is_refused
