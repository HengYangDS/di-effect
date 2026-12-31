---
subject: di-effect:decision:gateway-multi-worker
role: decision
state: canonical
decision_id: DR-0105
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0093
  updated_by: [DR-0107, DR-0108]
---

# DR-0105: The Gateway Service Pre-Forks a Configured Number of Worker Processes

## Context

DR-0093 left the gateway service on the standard library's single-process WSGI server and named
the worker count as separate work. On 2026-12-31 the owner's order continued deployment
hardening with multiple workers. The audit store (DR-0099) opens one SQLite connection per call
with WAL and a five-second busy timeout, so several processes can append to the same database.

## Decision

**`GatewayService` takes a `workers` count (default one) and the module entry point a
`--workers` flag; with more than one worker the service binds the socket once, forks that many
worker processes onto the shared socket and supervises them.**

- **Pre-fork after one bind.** The parent binds the socket once and prints the listening line
  once. It forks `workers` children; each child runs `serve_forever` on the shared listening
  socket and exits; the parent does not serve and waits for every child. With one worker the
  behaviour of DR-0093 is unchanged.
- **Supervision.** The parent installs SIGINT and SIGTERM handlers that terminate every child
  and then waits for them. A child that exits is not restarted and the remaining workers keep
  serving.
- **Validation.** `workers` must be an integer that is not a boolean and is at least one;
  more than one worker needs `os.fork` and is refused with `ValueError` where the platform has
  no fork. `--workers` defaults to one.
- **Shared audit store.** Each worker opens its own SQLite connection per call, which the
  store's WAL mode and busy timeout already support; the service adds no locking.

## Alternatives Rejected

- **A production WSGI server dependency such as gunicorn or uvicorn.** The standard library
  server pre-forked covers the worker count without a new dependency; a production runner
  stays separate work.
- **A thread pool inside one process.** Worker processes isolate a crash and a request from the
  others; threads would share the interpreter.
- **SO_REUSEPORT with one bound socket per worker.** Binding once and sharing the socket keeps
  one listening line and one port selection.

## Consequences and Boundary

DR-0093 is updated in part: `relations.updated_by` lists DR-0105, and the passage DR-0105 adds
under Evidence and Revisit carries "(Added to by DR-0105.)" with its link; the rest of DR-0093
stays in force. The Change `gateway-multi-worker` adds the worker count, its tests, the
data-platform requirement and the guide text. Out of scope and unproved: restarting a dead
worker, a worker thread pool, TLS termination, container deployment, and load distribution
measurements under sustained load.

## Evidence and Revisit

Read on 2026-12-31 from the unit tests
`tests/unit/di_effect_governance/test_gateway_service.py`: a service started with two workers
prints one listening line, has two child processes and answers a bearer request with 200; a
terminated service leaves no children; invalid worker counts are refused.

Revisit when a dead worker must be restarted, when TLS termination or a container deployment is
built, or when a production WSGI server replaces the standard library one.

TLS termination is added by [DR-0107](dr-0107-gateway-tls.md): the pre-forked workers inherit
the wrapped listening socket. (Added to by DR-0107.)

The service runs as a container image built from the workspace and a Compose stack by
[DR-0108](dr-0108-gateway-container.md): the image installs the governance package with the
`oidc` extra, runs as a non-root user and starts the module entry point, and the stack passes
the worker count. (Added to by DR-0108.)
