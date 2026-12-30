# data-platform Delta

## ADDED Requirements

### Requirement: The gateway service can terminate TLS with a certificate and key

The gateway service MUST accept a certificate path and a key path (or neither) and, when both
are set, wrap its bound listening socket in a TLS server context, announce the listening line
with `https`, and report an unreadable certificate or key as one configuration error line with
exit status 2. It MUST refuse a certificate without a key, a key without a certificate and a
blank path.

#### Scenario: HTTPS serves the gateway over a TLS socket

- GIVEN a self-signed certificate and key and the gateway service started as a process with
  both paths and port 0
- WHEN it prints its listening line and an HTTPS request without a bearer token is made
- THEN the listening line MUST name `https` and the request MUST receive the 401 answer over
  TLS
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_tls_serves_https_requests

#### Scenario: TLS configuration errors are refused

- GIVEN a certificate without a key, a key without a certificate and paths to a missing
  certificate file
- WHEN the service is built or run
- THEN the single option MUST raise `ValueError`, and the missing file MUST make the entry
  point write one error line and return status 2
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_tls_configuration_errors_are_refused
