# data-platform Delta

## ADDED Requirements

### Requirement: The gateway service runs as a container image built from the workspace

The repository MUST provide a Dockerfile that builds the gateway service image from the
workspace packages with the `oidc` extra and a non-root user, and a Compose stack that runs
that image with a policy list file, a TLS certificate and key, a worker count and an audit
database, publishing its HTTPS port on loopback only. The image MUST run the module entry
point as its entrypoint.

#### Scenario: The container serves HTTPS and verifies a bearer token

- GIVEN the Compose stack built from the workspace with a self-signed certificate and key, a
  policy list file and a stub provider reachable from the container
- WHEN an HTTPS request without a bearer token and an HTTPS request with a signed token are
  made to the published port
- THEN the first MUST receive 401 and the second MUST receive 200 listing only the allowed
  table
- Acceptance:
  tests/services/gateway/test_gateway_container.py::test_the_gateway_container_serves_https_and_verifies_a_token

#### Scenario: The container runs as a non-root user on loopback only

- GIVEN the gateway stack built from the workspace and started with a configuration directory
- WHEN its running container is inspected
- THEN its user MUST not be root, its entrypoint MUST be the gateway service module entry
  point, and its published HTTPS port MUST bind `127.0.0.1` only
- Acceptance:
  tests/services/gateway/test_gateway_container.py::test_the_gateway_container_runs_as_a_non_root_user_on_loopback
