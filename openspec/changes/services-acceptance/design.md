# Design: The Full Proof Runs the Service Tests

## Context

`nox -s services` starts the integration and Collector Compose stacks on free ports and runs
`tests/services/connectors`, `tests/services/e2e` and `tests/services/telemetry`. The full
proof does not run it, and neither CI pipeline does. The retrospective of 2026-12-31 asks for
`tests/services` to run in a proof or a scheduled check; the owner chose this on 2027-01-01.

## Goals / Non-Goals

- Goal: every full proof runs the default service test paths against the real Compose stacks,
  and fails when one of them fails.
- Non-goal: the opt-in service test paths, CI, and a scheduled task.

## Decisions

- **A proof gate, not a scheduled task.** The repository already declares its acceptance checks
  as proof gates (`ducklake-acceptance` runs the DuckLake acceptance the same way). A gate runs
  on every landing with the change that caused a regression, needs no new automation, and has
  no silent cadence. A scheduled task would add an entity with its own failure and notification
  path.
- **The `services` Nox session over its default paths.** The gate runs the same command a
  person runs, so the session's own fixtures and stack teardown are the check: command
  `uv run --frozen python -m nox -s services`, `kind = "test"`, `network_policy = "online"`,
  `timeout_seconds = 1800`, `writes_files = true`, `dimensions = ["services-acceptance"]`.
  The gate id joins `proof.code_correctness_gates`, which is the full proof set.
- **The opt-in paths stay out.** `tests/services/openmetadata` waits up to 300 seconds for its
  stack, `tests/services/gateway` builds an image, `tests/services/governance` starts Zitadel,
  and `tests/services/heavy/test_governance_provisions.py` starts the OrbStack Kubernetes
  cluster, which restarts the Docker engine and would stop the Compose stacks of the same run.
  They remain documented manual paths in `tools/README.md`.

## Risks / Trade-offs

- The proof now needs a running Docker daemon on the proof host. When Docker is not running the
  gate fails rather than skipping, which is the service tests' own rule: a stack that does not
  become healthy fails the tests that ask for it.
- Every full proof takes longer by the time the Compose stacks take to start.
- CI still does not run the proof, so CI still does not run the service tests.

## Migration Plan

None: a profile declaration, its test and documentation.

## Survey

`tool-survey` lists the installed Skills and tools; none covers this repository's proof gate
declaration, so the change reuses the existing gate declaration and Nox session.
