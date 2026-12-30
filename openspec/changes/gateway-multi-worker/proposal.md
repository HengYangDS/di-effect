# Proposal: Gateway Service Multi-Worker Mode

## Why

DR-0093 left the gateway service on the standard library's single-process WSGI server and named
the worker count as separate work. The owner's order of 2026-12-31 continues deployment
hardening with multiple workers. A single process handles one request at a time and a restart
or crash takes the whole edge down.

## What Changes

- `di_effect_governance.policy.gateway_http.service.GatewayService` takes a `workers` count
  (default 1) and the module entry point a `--workers` flag. With more than one worker, the
  service binds the socket once, forks that many worker processes that share it and supervises
  them, terminating them on an interrupt or a termination signal.
- Record the decision and its measured behaviour in DR-0105; DR-0093 is updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the gateway service can serve requests from several worker processes.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/gateway_http/service.py`.
- `tests/unit/di_effect_governance/test_gateway_service.py`.
- `docs/decisions/dr-0105-gateway-multi-worker.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0093-gateway-service.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/gateway-multi-worker/` (this change).
- Out of scope: worker restart after a crash, a production WSGI server dependency, TLS
  termination, container deployment and a worker thread pool.
