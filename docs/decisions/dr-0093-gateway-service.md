---
subject: di-effect:decision:gateway-service
role: decision
state: canonical
decision_id: DR-0093
decision_status: accepted
date: 2026-12-28
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0092
  updated_by: [DR-0097, DR-0099, DR-0105, DR-0107, DR-0108]
---

# DR-0093: The Gateway Service Serves the HTTP Edge as a Runnable Standard-Library WSGI Process

## Context

DR-0092 built `GatewayEdge` as a stdlib WSGI app and left a server deployment out of scope, so
the edge ran only in process during tests. On 2026-12-28 the owner asked whether the
orchestrator connects `TokenVerifier` to a real gateway service and delegated the choice of
form. The kit has no gateway service yet: no compose service, no console entry point and no
policy list loader from a file.

## Decision

**The kit ships `di_effect_governance.policy.gateway_http.service.GatewayService` and a module
entry point that load a policy list file, build the gateway edge and serve it on the standard
library WSGI server.**

- **Service object.** `GatewayService(edge, host="127.0.0.1", port=8080)` binds
  `wsgiref.simple_server.make_server` to the host and port; port 0 lets the operating system
  choose a port. `server()` returns the bound server and `serve_forever()` writes one JSON
  line with the listening URL to standard output, then serves until interrupted. Construction
  strips surrounding spaces from the host, refuses a blank host, an IPv6 host (the server is
  IPv4 only) and a port outside 0 to 65535 (a boolean port is refused). A wildcard bind
  `0.0.0.0` prints `127.0.0.1` as the listening host. The request handler writes no access
  line, so no query string reaches stderr.
- **Module entry point.** The module `di_effect_governance.policy.gateway_http.service` runs with
  the required flags `--issuer`, `--audience` and `--policy` (a JSON policy list file) and the
  optional flags `--host` (default 127.0.0.1), `--port` (default 8080), `--leeway`, `--ttl`,
  `--refresh-cooldown` and `--timeout`, which it passes to `GatewayEdge`. A negative leeway, a
  non-positive timeout, a missing or malformed policy file or an invalid host or port makes
  the process write one error line to standard error and exit with status 2.
- **Policy list loader.** `PolicyRule.from_payload` and `PolicyList.from_payload` in
  `declaration.py` invert `to_payload`: they refuse unknown keys and wrong types and keep the
  rule validation of actions, condition keys and expiry. The loader belongs to the policy list
  owner, so a later file or Git source uses the same schema.
- **Boundary.** The service adds process, argument and policy-file handling only. Token
  verification stays in `TokenVerifier`, the authorization decision in `AgentReadGateway` and
  HTTP handling in `GatewayEdge`; the server is the standard library's IPv4-only
  single-process WSGI server with no TLS termination and no access log.
- **Live measurement.** Against a real Zitadel v4.23.2 instance, a machine user with the
  `urn:di-effect:principal_kind` metadata value `service_account` and an Actions v2
  `rest_call` target whose webhook used the kit's `action_claims_response` issued an access
  token; the service subprocess ran with `--issuer http://localhost:18080` and the machine
  user's client id as `--audience`. The real token listed `curated.bars` and admitted a read
  of it with 200, a read of a table without a rule got 403, and a missing or tampered token
  got 401. As DR-0091 notes, the client id is the audience of a Zitadel client-credentials
  token; a deployed API should configure the project audience.

## Alternatives Rejected

- **A console script in `di-effect-cli`.** The module entry point runs the service from the
  governance package without a cross-package dependency.
- **A YAML or TOML service configuration file.** Command flags plus the JSON policy list keep
  one schema per fact; a second config format would duplicate the flags.
- **A production WSGI server dependency such as gunicorn or uvicorn.** One local process is
  the smallest runnable service; a production runner, worker count and TLS stay separate work.
- **A compose service in `tools/`.** A container deployment is a later step; the owner asked
  for the token verifier connected to a real gateway service, which the local process serves.

## Consequences and Boundary

DR-0092 is updated in part: `relations.updated_by` lists DR-0093, and the passage DR-0093 adds
under Evidence and Revisit carries "(Added to by DR-0093.)" with its link; the rest of DR-0092
stays in force. The Change `gateway-service` adds the service module, the policy list payload
loader, its tests, the data-platform requirement and the guide text. Out of scope and unproved:
a container or compose deployment, TLS termination, several worker processes, audit logging,
token introspection, write endpoints, and a Zitadel project-audience access token.

## Evidence and Revisit

Read on 2026-12-28 from the unit tests `tests/unit/di_effect_governance/test_gateway_http/service.py`:
a policy list round-trips through its payload and bad payloads are refused; the service
answers real HTTP requests over a bound socket with a 200 and a 401; the module entry point
runs as a subprocess, prints its listening URL and answers a request; invalid service
configuration is refused. The live probe is
`build/evidence/gateway-service/probe_gateway_http/service.py` with `probe-results.json`; its
Zitadel containers, network and secret files were removed after the run.

The service records each served read decision by [DR-0097](dr-0097-gateway-read-audit.md); by
[DR-0099](dr-0099-audit-store.md) its sink is `GatewayService.audit_sink`, built from
`--audit-db FILE` as the append-only SQLite audit store, or in memory without the option.
(Added to by DR-0097; updated by DR-0099.)

Revisit when the service is deployed behind a proxy or several workers, when the policy list
comes from a Git source or another file format, or when audit sink shipping or write
endpoints enter.

The service pre-forks a configured worker count by
[DR-0105](dr-0105-gateway-multi-worker.md): `GatewayService.workers` and `--workers` bind the
socket once, fork that many children sharing it and supervise them. (Added to by DR-0105.)

The service terminates TLS when a certificate and key are given by
[DR-0107](dr-0107-gateway-tls.md): the bound listening socket is wrapped in a standard library
TLS server context and the listening line names `https`. (Added to by DR-0107.)

The service runs as a container image built from the workspace and a Compose stack by
[DR-0108](dr-0108-gateway-container.md): the image installs the governance package with the
`oidc` extra, runs as a non-root user and starts the module entry point, and the stack mounts
the policy list file, the certificate and the key and keeps the audit database in a named
volume. (Added to by DR-0108.)
