# data-platform Delta

## ADDED Requirements

### Requirement: DolphinDB OAuth 2.0 bridge adds the scope and forwards token and userinfo

The kit MUST provide a WSGI bridge for DolphinDB's OAuth 2.0 client-credentials login whose
`/token` path forwards a form POST adding the configured scope when none is given and whose
`/userinfo` path forwards a bearer GET to the configured userinfo endpoint.

#### Scenario: Token requests gain the scope

- GIVEN a bridge and a token request without a scope
- WHEN the bridge forwards it
- THEN the upstream MUST receive the form fields plus the configured scope and the upstream
  status, content type and body MUST pass through
- Acceptance:
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_token_request_gains_the_scope_and_passes_the_response_through

#### Scenario: Scope, userinfo and errors

- GIVEN a token request with a scope, a custom scope, a bearer userinfo request, wrong paths or
  methods, an upstream error and an unreachable upstream
- WHEN the bridge forwards them
- THEN an existing scope MUST be kept, userinfo MUST carry the bearer header, other paths or
  methods MUST be refused without an upstream call, and upstream errors MUST pass through while
  an unreachable upstream MUST return 502
- Acceptance:
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_a_token_request_with_a_scope_keeps_it_and_a_custom_scope_is_used,
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_userinfo_is_forwarded_with_the_bearer_token,
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_wrong_path_or_method_is_refused_without_an_upstream_call,
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_an_upstream_error_status_is_passed_through,
  tests/unit/di_effect_governance/test_dolphindb_oauth_bridge.py::test_unreachable_upstream_returns_bad_gateway
