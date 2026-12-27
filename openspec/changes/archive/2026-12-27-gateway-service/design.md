# Design: Runnable Gateway Service

## Context

`GatewayEdge` (DR-0092) authenticates bearer tokens with `TokenVerifier` and serves
`AgentReadGateway` over WSGI, but the kit had no process that binds it, no policy list loader
from a file and no entry point. The policy list model `PolicyList` lives in
`declaration.py` with a `to_payload` and no inverse.

## Goals / Non-Goals

- Goals: a small stdlib WSGI service object and module entry point that load a JSON policy
  list file, build the gateway edge from command flags and serve it over HTTP; payload loaders
  for the policy list; tests; a decision record; a live run against Zitadel.
- Non-Goals: a container or compose service; TLS; multiple workers; request logging; write
  endpoints; a second configuration format.

## Decisions

- **Service object and module entry point.** `GatewayService(edge, host="127.0.0.1",
port=8080)` binds `wsgiref.simple_server.make_server`; port 0 lets the operating system pick
  a port. `serve_forever()` writes one JSON line with the listening URL to standard output and
  serves until interrupted. `python -m di_effect_governance.policy.gateway_http.service --issuer URL
--audience AUD --policy FILE` accepts optional `--host`, `--port`, `--leeway`, `--ttl`,
  `--refresh-cooldown` and `--timeout`. Construction strips the host, refuses a blank host, an
  IPv6 host and a port outside 0 to 65535. A wildcard bind prints `127.0.0.1`, the request
  handler writes no access line, and a configuration error makes the process print one line to
  standard error and exit with status 2.
- **Policy list loader at its owner.** `PolicyRule.from_payload` and `PolicyList.from_payload`
  invert `to_payload`, refuse unknown keys and wrong types, and keep the rule validation of
  actions, condition keys and expiry.
- **One namespace for the gateway HTTP edge.** The edge and its runnable service are two
  responsibility modules of one concept, so they live under `policy/gateway_http/` as
  `edge.py` and `service.py`, with an `__init__.py` holding only a module docstring; sibling
  prefix-family modules in `policy/` would break the package isolation rule. The existing
  `policy/gateway.py` keeps its path.
- **One schema per fact.** Flags carry the edge settings and the policy file carries only the
  policy list; no service config file duplicates the flags.
- **Boundary.** Authentication stays in `TokenVerifier` and `GatewayEdge`, the read decision
  in `AgentReadGateway`; the service adds process, argument and policy-file handling only.
- **Live run.** Against Zitadel v4.23.2, a machine user with the
  `urn:di-effect:principal_kind` metadata value `service_account` and an Actions v2 `rest_call`
  target using the kit's `action_claims_response` issued a real access token; the service
  subprocess ran with the instance issuer and the machine user's client id as the audience
  and answered 200 for an allowed table, 403 for a table without a rule and 401 for a missing
  or tampered token.

## Risks / Trade-offs

- The standard library server is single-process and single-threaded; a concurrent or
  production load needs another WSGI server, which is out of scope.
- The service has no TLS termination and no request logging; a deployment must put it behind a
  proxy or add those.
- A Zitadel client-credentials token carries the client id as audience; a deployed API should
  configure the project audience (DR-0091).

## Verification

- Unit tests in `tests/unit/di_effect_governance/test_gateway_service.py`: payload round trip
  and bad payload refusal; the service answers real HTTP over a bound socket; the module entry
  point runs as a subprocess and answers a request; invalid configuration is refused.
- The live probe `build/evidence/gateway-service/probe_gateway_service.py` with its
  `probe-results.json`.
- `openspec validate --all --strict --json`, Ruff, the type check and the governance tests.
