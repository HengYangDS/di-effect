# Proposal: Gateway Service Container Image and Compose Stack

## Why

DR-0093, DR-0105 and DR-0107 built the gateway service as a runnable process with a worker
count and TLS termination and left container deployment to a later step. The owner's order of
2026-12-31 ends deployment hardening with containerization. The image and the Compose stack
give the service a deployable artifact built from the workspace packages and a loopback-only
local stack that its service test builds and runs.

## What Changes

- `tools/gateway/Dockerfile` builds the gateway service image from the workspace: Python 3.14
  and uv from a digest-pinned base image, the governance package installed with the `oidc`
  extra, the module entry point as the entrypoint and a non-root user.
- `tools/gateway/docker-compose.gateway.yml` runs the image with a policy list file, a TLS
  certificate and key, a worker count and an audit database, publishing its HTTPS port on
  loopback only.
- A service test builds the stack and proves HTTPS answers, token verification against a stub
  provider and the refusal of a missing token from inside the container.
- Record the decision in DR-0108; DR-0093, DR-0105 and DR-0107 are updated in part.
- Update the data-platform spec, the governance guide, the tools README and CONTRIBUTING.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the gateway service runs as a container image built from the workspace.

## Impact

- `tools/gateway/Dockerfile`, `tools/gateway/Dockerfile.dockerignore`,
  `tools/gateway/docker-compose.gateway.yml` (new).
- `tests/services/conftest.py`, `tests/services/gateway/test_gateway_container.py`,
  `tests/unit/di_effect_governance/test_gateway_edge.py` (stub provider host parameters).
- `docs/decisions/dr-0108-gateway-container.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0093-gateway-service.md`, `docs/decisions/dr-0105-gateway-multi-worker.md`,
  `docs/decisions/dr-0107-gateway-tls.md`,
  `docs/guides/data-platform/governance-observability.md`, `tools/README.md`,
  `CONTRIBUTING.md`.
- `openspec/changes/gateway-container/` (this change).
- Out of scope: a published image registry, image signing, orchestration beyond Compose,
  certificate issuance, and a container healthcheck.
