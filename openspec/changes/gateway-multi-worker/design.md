# Design: Gateway Service Multi-Worker Mode

## Context

`GatewayService` (DR-0093) binds `wsgiref.simple_server.make_server` and serves in one process;
`serve_forever` prints one JSON listening line and serves until interrupted. The audit store
(DR-0099) opens one SQLite connection per call with WAL and a five-second busy timeout, so
several processes can append to the same database. The owner's order of 2026-12-31 asks for
multiple workers; TLS, containers and a production WSGI server stay separate work.

## Goals / Non-Goals

- Goals: a `workers` count on the service and a `--workers` flag; pre-fork worker processes
  sharing the bound socket; a single listening line; tests; a decision record; the spec delta and
  guide text.
- Non-Goals: restarting a dead worker, a worker thread pool, TLS termination, a container
  deployment, a WSGI server dependency.

## Decisions

- **Pre-fork after one bind.** With `workers` above one, the parent binds the socket once,
  prints the listening line once, forks `workers` children and each child runs
  `server.serve_forever()` on the shared listening socket, then exits; the parent does not
  serve and waits for all children. With `workers` one the behaviour is unchanged.
- **Supervision.** The parent installs SIGINT and SIGTERM handlers that terminate every child
  and then waits for them; a dead child is not restarted and the remaining workers keep
  serving. Children inherit the listening socket and the signal default.
- **Validation.** `workers` must be an integer (a boolean is refused) of at least one; more
  than one worker needs `os.fork` and is refused with `ValueError` where the platform has no
  fork. The CLI flag `--workers` defaults to one and reaches `GatewayService` through
  `build_service`.
- **Shared audit store.** Each worker opens its own SQLite connection per call, which the
  store's WAL mode and busy timeout already support; the service adds no locking.

## Survey

`tool-survey "gateway service multiple worker processes"` ran on 2026-12-31: the standard
library has no pre-fork WSGI server; `wsgiref.simple_server` and `os.fork` cover the need
without a new dependency.

## Risks / Trade-offs

- A crashed worker is not restarted until the service is restarted.
- A platform without `os.fork` can run only one worker.
- Under load, requests are distributed by the kernel's accept on the shared socket; no worker
  affinity is promised.

## Migration Plan

None: the default of one worker keeps the current behaviour.
