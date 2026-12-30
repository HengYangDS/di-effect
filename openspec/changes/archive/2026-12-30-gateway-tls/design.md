# Design: Gateway Service TLS Termination

## Context

`GatewayService` (DR-0093, DR-0105) binds `wsgiref.simple_server.make_server` and serves plain
HTTP in one or several pre-forked worker processes. The owner's order of 2026-12-31 pairs
containerization with TLS; a container deployment needs the service to accept HTTPS. The
standard library `ssl` module wraps a bound listening socket in a TLS server context without a
new dependency.

## Goals / Non-Goals

- Goals: `tls_cert` and `tls_key` on the service and `--tls-cert` and `--tls-key` flags; an
  HTTPS listening line; configuration errors reported as one line; tests; a decision record;
  the spec delta and guide text.
- Non-Goals: certificate issuance or renewal, client certificate authentication, a reverse
  proxy, and container deployment.

## Decisions

- **Wrap the listening socket.** When both paths are set, `server()` loads the certificate
  chain and key into `ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)` and wraps the bound listening
  socket with `wrap_socket(server_side=True)`; pre-forked workers inherit the wrapped socket,
  so the worker count needs no change. `--tls-cert` without `--tls-key` or the reverse raises
  `ValueError` at construction.
- **Announce the scheme.** The listening line names `https://` when TLS is on and `http://`
  otherwise.
- **Fail as one configuration line.** `build_service` loads the certificate chain once so a
  missing or unreadable certificate or key raises `OSError` before serving, and `main` reports
  it as one line with exit status 2 like the other configuration errors.
- **Verify nothing about the certificate.** The service does not check the certificate's
  subject, validity dates or chain; that stays with the caller who provides it.

## Survey

`tool-survey "gateway service TLS termination with Python standard library ssl"` ran on
2026-12-31: the standard library `ssl` covers TLS server wrapping without a new dependency; no
installed Skill or library is needed.

## Risks / Trade-offs

- The service holds the certificate and key files and reloads them only at start; renewal needs
  a restart.
- A client must trust the certificate; the tests use a self-signed certificate and disable
  verification on the client side only.
- The standard library server performs the TLS handshake inside its single-threaded accept
  loop and sets no handshake timeout, so a client that opens a connection and never sends a
  ClientHello stalls one worker until the connection closes; a threading server stays out of
  scope.

## Migration Plan

None: without the flags the service serves plain HTTP as before.
