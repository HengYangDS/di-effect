---
subject: di-effect:decision:gateway-tls
role: decision
state: canonical
decision_id: DR-0107
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: [DR-0093, DR-0105]
  updated_by: [DR-0108]
---

# DR-0107: The Gateway Service Terminates TLS with a Certificate and Key

## Context

DR-0093 left the gateway service on the standard library WSGI server with no TLS termination,
and DR-0105 added pre-forked workers. The owner's order of 2026-12-31 pairs containerization
with TLS. The gateway verifies bearer tokens and records audit records, so its HTTP traffic
must not cross the network in plain text. The standard library `ssl` module wraps a bound
listening socket in a TLS server context without a new dependency.

## Decision

**`GatewayService` takes `tls_cert` and `tls_key` paths and the module entry point `--tls-cert`
and `--tls-key` flags; with both set, the bound listening socket is wrapped in a TLS server
context, the listening line names `https`, and an unreadable certificate or key is one
configuration error line.**

- **Wrap the listening socket.** `server()` loads the certificate chain and key into
  `ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)` and wraps the bound listening socket with
  `wrap_socket(server_side=True)`; pre-forked workers inherit the wrapped socket, so the worker
  count needs no change.
- **Both or neither.** `--tls-cert` without `--tls-key` or the reverse, and a blank path, raise
  `ValueError` at construction.
- **Announce the scheme.** The listening line names `https://` when TLS is on and `http://`
  otherwise.
- **Fail as one configuration line.** `build_service` loads the certificate chain once so a
  missing or unreadable certificate or key raises `OSError` before serving, and `main` reports
  it as one line with exit status 2 like the other configuration errors.
- **Verify nothing about the certificate.** The service does not check the certificate's
  subject, validity dates or chain; that stays with the caller who provides it.
- **Handshake limit.** The standard library server performs the TLS handshake inside its
  single-threaded accept loop with no handshake timeout, so a client that connects and never
  sends a ClientHello stalls one worker until the connection closes; a threading server stays
  out of scope.

## Alternatives Rejected

- **A reverse proxy in front of a plain HTTP service.** A proxy adds a service to run and
  configure; the standard library TLS context terminates TLS in the service itself, and a proxy
  can still sit in front when needed.
- **An asynchronous server dependency such as uvicorn or hypercorn.** The service stays on the
  standard library server; TLS does not need a new dependency.
- **Automatic certificate issuance.** Issuance and renewal belong to the deployment, not the
  service; the service loads the files it is given.

## Consequences and Boundary

DR-0093 is updated in part: `relations.updated_by` lists DR-0107, and the passage DR-0107 adds
under Evidence and Revisit carries "(Added to by DR-0107.)" with its link; DR-0105 is updated in
part the same way for the wrapped socket inherited by workers. The Change `gateway-tls` adds
the options, its tests, the data-platform requirement and the guide text. Out of scope and
unproved: certificate issuance or renewal, client certificate authentication, a reverse proxy,
and container deployment.

## Evidence and Revisit

Read on 2026-12-31 from the unit tests
`tests/unit/di_effect_governance/test_gateway_service.py`: a service started as a process with a
self-signed certificate and key prints an `https://` listening line and answers an HTTPS request
without a token with 401 over TLS; one TLS path alone is refused and a missing file makes the
entry point write one error line and return status 2.

The service runs as a container image built from the workspace and a Compose stack by
[DR-0108](dr-0108-gateway-container.md): the stack mounts the certificate and the key
read-only at `/etc/gateway` and the container serves HTTPS with them. (Added to by DR-0108.)

Revisit when certificate renewal without a restart is needed, when client certificates enter,
or when a reverse proxy or container deployment is built.
