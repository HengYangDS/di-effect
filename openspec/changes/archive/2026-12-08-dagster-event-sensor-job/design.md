# Design

## Context

`DagsterAdapter` projects a compiled pipeline into Dagster definitions in
`di_effect_orchestration.platforms.dagster`. Each SDK constructor receives a keyword set filtered by
`supported_kwargs`, which keeps an argument when the constructor's signature names it. The schedule
builder already chooses one of `job` and `job_name`; the event sensor builder offers both, and since
`SensorDefinition` names both, both pass the filter. Dagster then refuses the definition.

The proof never installs Dagster. The projection's unit tests replace the SDK with a module double,
so they prove what the adapter passes, not what Dagster accepts.

## Goals / Non-Goals

**Goals:**

- The examples' code location loads in the locked Dagster release.
- The proof fails when a Dagster definition that the adapter emits is one Dagster refuses.

**Non-Goals:**

- Proving the other providers' projections in their SDKs.
- Running a Dagster daemon or a scheduled run in the proof; loading the definitions is the boundary.

## Decisions

### D1 — The sensor names its job as `job`, and only that

The sensor builder passes the job object as `job`. The locked Dagster names `job` on
`SensorDefinition`, and the job object is what the projection already holds, so no name has to be
derived. The schedule builder's `job_name` fallback exists for an SDK that lacks `job`; the sensor
does not need one, because the declared floor of the `dagster` extra already names `job`.

### D2 — Dagster joins the `test` group, so `behavior` loads the code location

The root `test` group lists the extras whose real library a test exercises instead of a double. Adding
`di-effect-orchestration[dagster]` there puts Dagster in the environment of the `behavior` and
`python-matrix` gates, and the integration test imports the code location in it.

Alternatives considered:

- The `services` group: its tests run only when `nox -s services` is invoked, never in the proof, so a
  refused definition would again pass every gate.
- A stricter double that refuses `job` beside `job_name`: it restates one of Dagster's rules in the
  repository and drifts from the next one; the real library is the only authority on what it accepts.
- A separate Nox session for provider SDKs: a second place to run tests and a second proof
  obligation, for one import.

### D3 — The integration test asks Dagster itself, then asserts what the projections declare

The test imports `examples/data_platform/stacks/dagster/repository.py`, passes its definitions to
Dagster's own `Definitions.validate_loadable`, which checks that every job, schedule and sensor can
be resolved and that no names collide, and asserts the names of the jobs, schedules and sensor. A
projection added to the location without a matching assertion still has to load and validate.

The survey before writing the test found no installed skill, library entry or agent CLI for the
check. Dagster offers two of its own: `Definitions.validate_loadable`, which its documentation
names for unit tests, and the `dagster definitions validate` command, which loads code locations
through a Dagster instance in a separate process. The first runs in the proof's process and is
used; the second adds an instance and a subprocess for the same verdict.

## Risks / Trade-offs

- The proof environment grows by Dagster and its dependencies. They come from the existing lock and
  its cache, and the import is the only work the test adds.
- A future Dagster release may refuse another argument. The lock pins the release, so such a change
  arrives with a lock refresh and fails the proof of that refresh, which is where it belongs.
