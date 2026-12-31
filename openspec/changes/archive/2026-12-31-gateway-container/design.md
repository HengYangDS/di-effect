# Design: Gateway Service Container Image and Compose Stack

## Context

`GatewayService` (DR-0093, DR-0105, DR-0107) runs the HTTP edge over TLS with a configurable
worker count through the module entry point `di_effect_governance.policy.gateway_http.service`,
and each of those records left container deployment out of scope. The owner's order of
2026-12-31 ends deployment hardening with containerization. The repository is a uv workspace:
the governance package depends on the core and standard-library packages of the same workspace,
which no package index serves.

## Goals / Non-Goals

- Goals: a Dockerfile that builds the gateway image from the workspace; a Compose stack in
  `tools/gateway/` that runs the image with a policy list, TLS certificate and key, workers and
  an audit database; a service test that builds and runs the stack; a decision record; the spec
  delta and the guide text.
- Non-Goals: a published image registry, image signing, orchestration beyond Compose,
  certificate issuance, and a container healthcheck.

## Decisions

- **One image stage from the workspace.** The Dockerfile starts from
  `ghcr.io/astral-sh/uv:0.14.0-python3.14-trixie-slim` pinned by index digest, copies
  `pyproject.toml`, `uv.lock`, `VERSION`, `LICENSE`, `NOTICE` and `packages/`, and runs
  `uv sync --frozen --no-dev --no-editable --package di-effect-governance --extra oidc`. The
  image therefore holds the governance package with PyJWT and cryptography, and nothing of the
  test or check groups. `tools/gateway/Dockerfile.dockerignore` keeps `.git`, `.venv`, `build`
  and bytecode out of the build context.
- **Non-root entry point.** The image creates the system user `gateway` (uid 10001), owns
  `/var/lib/gateway` to that user for the audit database, sets `USER gateway` and uses the
  module entry point as the entrypoint, so the Compose `command` holds only the service flags.
- **Compose stack with mounted configuration.** `tools/gateway/docker-compose.gateway.yml`
  builds the image with the repository root as context and runs it with `--issuer`, `--audience`,
  `--policy`, `--host 0.0.0.0`, `--port 8443`, `--tls-cert`, `--tls-key`, `--workers` and
  `--audit-db`. The directory named by `DI_EFFECT_IT_GATEWAY_CONFIG` holds `policy.json`,
  `cert.pem` and `key.pem` and is mounted read-only at `/etc/gateway`; the audit database lives
  in the named volume `gateway-audit` at `/var/lib/gateway`. The HTTPS port is published on
  `127.0.0.1` only, and `host.docker.internal` is mapped to the host gateway so a container
  reaches a provider on the host.
- **Service test builds and runs the stack.** `tests/services/conftest.py` gains a `gateway`
  fixture that writes a self-signed certificate, a policy list and a stub provider bound to
  every interface and advertising `host.docker.internal`, starts the stack with a build through
  the shared `_stack` helper, and polls the HTTPS port until it answers 401. The configuration
  directory sits in the system temporary directory with mode 0755 so the container's user can
  traverse it. The test asserts the 401 for a missing token and a 200 with a signed token
  listing only the allowed table, and inspects the running container for the non-root user, the
  module entrypoint and the loopback-only port publication.
- **Run separately like the OpenMetadata stack.** The gateway stack needs a Docker build and is
  run as `nox -s services -- tests/services/gateway`; the default `services` paths stay as
  they are.

## Survey

`tool-survey "Dockerfile and compose stack for the gateway service with an HTTPS container
test"` ran on 2026-12-31: no installed Skill covers a repository Dockerfile or Compose stack;
the image uses the official uv base image and the official `uv sync --frozen` install from the
lockfile.

## Risks / Trade-offs

- The image installs from PyPI during the build; the lockfile pins every version, and the base
  image is pinned by digest.
- `host.docker.internal` and the published loopback port rely on Docker Desktop's port
  forwarding; the test verifies the container certificate against the self-signed certificate
  as its CA.
- The container has no healthcheck; the fixture polls the HTTPS port instead.
- Every `nox -s services -- tests/services/gateway` run rebuilds the image layers changed since
  the last build; the Docker layer cache keeps unchanged layers.

## Migration Plan

None: no package code changes; the stack and image are new files.
