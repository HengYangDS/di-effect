---
subject: di-effect:decision:gateway-container
role: decision
state: canonical
decision_id: DR-0108
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: [DR-0093, DR-0105, DR-0107]
---

# DR-0108: The Gateway Service Runs as a Container Image and Compose Stack Built from the Workspace

## Context

DR-0093, DR-0105 and DR-0107 left the gateway service as a runnable process with a worker count
and TLS termination and named container deployment as later work. The owner's order of 2026-12-31
ends deployment hardening with containerization. The repository is a uv workspace whose
governance package depends on the core and standard-library packages of the same workspace,
which no package index serves, so the image builds them from the lockfile. A probe on
2026-12-31 built the image from the workspace and ran it over TLS: the container printed
`{"listening": "https://127.0.0.1:8443"}` and answered an HTTPS request without a token with 401
and the `WWW-Authenticate: Bearer` header (`build/evidence/gateway-container/probe-results.json` and
`ticket-build.out`).

## Decision

**`tools/gateway/Dockerfile` builds the gateway service image from the workspace and
`tools/gateway/docker-compose.gateway.yml` runs it with the service flags, a mounted
configuration directory and a named audit volume.**

- **One image stage from the workspace.** The image starts from
  `ghcr.io/astral-sh/uv:0.14.0-python3.14-trixie-slim` pinned by index digest, copies
  `pyproject.toml`, `uv.lock`, `VERSION`, `LICENSE`, `NOTICE` and `packages/`, and runs the
  frozen workspace sync of the governance package with its `oidc` extra and no dev groups. The
  image holds the governance package with PyJWT and cryptography and nothing of the test or
  check groups. `tools/gateway/Dockerfile.dockerignore` keeps `.git`, `.venv`, `build` and
  bytecode out of the build context.
- **Non-root entry point.** The image creates the system user `gateway` (uid 10001), gives it
  `/var/lib/gateway` for the audit database, sets that user as the container user and uses the
  module entry point as the entrypoint, so the Compose command holds only the service flags.
- **Compose stack with mounted configuration.** The stack builds the image with the repository
  root as context and runs it with `--issuer`, `--audience`, `--policy`, `--host 0.0.0.0`,
  `--port 8443`, `--tls-cert`, `--tls-key`, `--workers` and `--audit-db`. The directory named
  by `DI_EFFECT_IT_GATEWAY_CONFIG` holds `policy.json`, `cert.pem` and `key.pem` and is mounted
  read-only at `/etc/gateway`; the audit database lives in the named volume `gateway-audit` at
  `/var/lib/gateway`. The HTTPS port is published on `127.0.0.1` only, and `host.docker.internal`
  is mapped to the host gateway so a container reaches a provider on the host.
- **Service test builds and runs the stack.** A `gateway` fixture in the service tests starts
  the stack with a build, a self-signed certificate, a policy list and a stub provider bound to
  every interface advertising `host.docker.internal`, in a configuration directory under the
  system temporary directory with mode 0755; the test `tests/services/gateway` checks the 401
  for a missing token and a 200 with a signed token listing only the allowed table, and
  inspects the running container for the non-root user, the module entrypoint and the
  loopback-only publication. It runs in the services session with the path
  `tests/services/gateway` and stays out of the default service test paths.

## Alternatives Rejected

- **Installing the packages from PyPI.** The workspace packages are not published to a package
  index; the lockfile and the workspace sources are the one source of the image.
- **A published image registry and a stack that pulls the image.** Publishing and signing
  images need a registry and credentials; building from the checkout is the smallest
  deployable artifact that this probe measured.
- **Running the service as root in the image.** The non-root user costs one `useradd` and keeps
  the service off the container's root account.
- **A multi-stage build with a separate runtime stage.** One stage from the uv image holds the
  Python runtime and the lockfile install; a second stage would copy the same virtual
  environment for no measured gain.
- **A container healthcheck.** The status endpoint has no unauthenticated path; a healthcheck
  would duplicate the service's token check, so the fixture polls the HTTPS port instead.

## Consequences and Boundary

DR-0093, DR-0105 and DR-0107 are updated in part: each lists DR-0108 in
`relations.updated_by` and carries a passage under Evidence and Revisit with
"(Added to by DR-0108.)" and its link. The Change `gateway-container` adds the Dockerfile, the
Compose stack, the service fixture and test, the data-platform requirement, the guide text and
the tools and contribution notes. Out of scope and unproved: a published image registry, image
signing, orchestration beyond Compose, certificate issuance, a container healthcheck, and the
image built on a Linux host or another architecture.

## Evidence and Revisit

The probe on 2026-12-31 built the image from the workspace and ran it with a self-signed
certificate, a policy list, two workers and port 8443: the container printed an `https`
listening line and answered a request without a token with 401 over TLS
(`build/evidence/gateway-container/probe-results.json`). The service test in
`tests/services/gateway/test_gateway_container.py` builds and runs the stack with the stub
provider.

Revisit when an image registry or signing enters, when the service gains an unauthenticated
health endpoint, or when a Linux or multi-architecture image build is needed.
