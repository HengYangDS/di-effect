# Proposal: Gateway Service TLS Termination

## Why

DR-0093 left the gateway service on the standard library WSGI server with no TLS termination,
and DR-0105 added worker processes. The owner's order of 2026-12-31 continues deployment
hardening with containerization and TLS. The gateway verifies bearer tokens and records audit
records, so its HTTP traffic must not cross the network in plain text.

## What Changes

- `di_effect_governance.policy.gateway_http.service.GatewayService` takes `tls_cert` and
  `tls_key` paths and the module entry point `--tls-cert` and `--tls-key` flags. With both set,
  the bound listening socket is wrapped with the standard library TLS server context, the
  listening line names `https`, and a certificate that cannot be loaded is reported as one
  configuration error line.
- Record the decision in DR-0107; DR-0093 and DR-0105 are updated in part.
- Update the data-platform spec and the governance guide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the gateway service can terminate TLS with a certificate and key.

## Impact

- `packages/di-effect-governance/src/di_effect_governance/policy/gateway_http/service.py`.
- `tests/unit/di_effect_governance/test_gateway_service.py`.
- `docs/decisions/dr-0107-gateway-tls.md` (new), `docs/decisions/README.md`,
  `docs/decisions/dr-0093-gateway-service.md`, `docs/decisions/dr-0105-gateway-multi-worker.md`,
  `docs/guides/data-platform/governance-observability.md`.
- `openspec/changes/gateway-tls/` (this change).
- Out of scope: certificate issuance or renewal, client certificate authentication, a reverse
  proxy, and container deployment.
