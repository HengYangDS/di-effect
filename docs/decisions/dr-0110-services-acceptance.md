---
subject: di-effect:decision:services-acceptance
role: decision
state: canonical
decision_id: DR-0110
decision_status: superseded
date: 2027-01-01
relations:
  current_owner: ../../openspec/specs/repository-checks/spec.md
  superseded_by: DR-0111
---

# DR-0110: The Full Proof Runs the Service Tests

> Superseded by [DR-0111](dr-0111-services-acceptance-host.md) on 2027-01-01. This record no
> longer governs.

## Context

> Superseded by [DR-0111](dr-0111-services-acceptance-host.md) on 2027-01-01. This record no
> longer governs.

The services Nox session starts the integration and Collector Compose stacks on free ports and runs
`tests/services/connectors`, `tests/services/e2e` and `tests/services/telemetry`. Neither the
full proof nor CI runs that session, so a regression in a connector, the quant daily example or
the OpenTelemetry plugin against the started services is found only when a person runs the
session on this host. The deep retrospective of 2026-12-31 names the gap; the owner chose on
2027-01-01 to wire the service tests into a check.

## Decision

> Superseded by [DR-0111](dr-0111-services-acceptance-host.md) on 2027-01-01. This record no
> longer governs.

**The full proof runs the default `services` Nox session through a `services-acceptance` gate
declared in `.ethos/profile.toml`.**

- The gate runs the same command a person runs, the services Nox session through uv run,
  with kind test, the online network policy, the 1800-second timeout, file writes allowed and
  the dimension services-acceptance. Its id joins `proof.code_correctness_gates`, which is
  the full proof set, and a unit test in `tests/unit/repository/test_proof_gates.py` pins the
  declaration.
- **A proof gate rather than a scheduled task.** The repository already declares checks that
  need a started environment as proof gates: `ducklake-acceptance` runs the DuckLake acceptance
  the same way. A gate runs on every landing with the change that caused a regression and adds
  no automation with its own cadence and failure path.
- **The opt-in paths stay out.** `tests/services/openmetadata` waits up to 300 seconds for its
  stack, `tests/services/gateway` builds an image, `tests/services/governance` starts Zitadel,
  and `tests/services/heavy/test_governance_provisions.py` starts the OrbStack Kubernetes
  cluster, which restarts the Docker engine and would stop the Compose stacks of the same run.
  They remain manual paths in `tools/README.md`.

## Alternatives Rejected

> Superseded by [DR-0111](dr-0111-services-acceptance-host.md) on 2027-01-01. This record no
> longer governs.

- **A scheduled task running the service tests.** It adds an entity with its own schedule,
  notification and failure path, and a change that breaks a service test could land before the
  next run; the proof already runs on every landing.
- **Running the service tests in CI.** The GitHub runners have no OrbStack Kubernetes cluster
  and no Zitadel or OpenMetadata images; the default session needs a Docker daemon and would
  lengthen every CI run for a check the proof already runs on the host that lands.
- **Including the opt-in paths in the gate.** They take minutes each, one restarts the Docker
  engine, and they were built as separate manual acceptances; the gate covers the session's
  default paths.

## Consequences and Boundary

> Superseded by [DR-0111](dr-0111-services-acceptance-host.md) on 2027-01-01. This record no
> longer governs.

The Change `services-acceptance` adds the gate declaration, its unit test, the
`repository-checks` requirement and the notes in CONTRIBUTING and the tools README. The proof
now needs a running Docker daemon on the proof host, and a gate that cannot start the stacks
fails rather than skips. Out of scope and unproved: the opt-in service test paths, the service
tests in CI, and a scheduled run.

## Evidence and Revisit

> Superseded by [DR-0111](dr-0111-services-acceptance-host.md) on 2027-01-01. This record no
> longer governs.

The retrospective of 2026-12-31 records that `tests/services` runs only locally; the
`services` Nox session and its default paths are documented in CONTRIBUTING and
`tools/README.md`. The gate runs on the next full proof and its outcome is the evidence.

Revisit when CI runs the proof, when the opt-in paths become fast enough for every proof, or
when a scheduled check is preferred to a per-landing gate.
