# Design

## Context

A Dagster workspace entry that names a module or file without an attribute is resolved by Dagster's
autodiscovery: Dagster imports the module and takes the one `Definitions` object bound at its top
level, and refuses a module that binds more than one. A leading underscore does not exempt a binding.
The examples' code location built its quant daily and hot path projections as module constants and
merged them with the archive projections into `defs`, so it bound three.

The previous Change, `dagster-event-sensor-job`, chose `Definitions.validate_loadable` on the
imported `defs` over `dagster definitions validate` in its design (D3), holding that the two give the
same verdict. They do not: `validate_loadable` checks the object it is handed, while the command
first finds the object the way a workspace does. The proposal states the consequence.

## Goals / Non-Goals

**Goals:**

- The examples' code location loads in Dagster with no attribute named.
- The proof fails when Dagster's loader refuses the module.

**Non-Goals:**

- Running a Dagster daemon or a scheduled run in the proof.
- The other providers' code locations.

## Decisions

### D1 — One `Definitions` binding at module scope

A private function builds the three projections and returns their merge; the module binds its result
to `defs` and nothing else of that type. The merge keeps its three named inputs inside one scope, and
nothing outside the module reads them: the stack test replaces the projection builders, not the
module's names.

Alternatives considered:

- Document `attribute: defs` as required. It puts on every consumer a rule the module can remove
  itself, against a docstring that already promises a plain module load.
- Merge inline without naming the inputs. It works, but the three projections and their arguments
  read better as named values in a function than as one nested call.

### D2 — The proof loads the module through `dagster definitions validate`

The new test runs `python -m dagster definitions validate -m <module> -d <repository root>` in a
subprocess, with `DAGSTER_HOME` set to a temporary directory whose `dagster.yaml` turns telemetry off,
and asserts that it exits with 0. The command is Dagster's public way to load code locations as a
workspace does. The function it uses to find the object is private to Dagster, and calling it would
bind the proof to an internal name.

The locked release marks the command as superseded by `dg check defs`, which needs Dagster's separate
`dg` toolchain and a `dg` project. The lock pins the release, so a removal of the command would arrive
with a lock refresh and fail that refresh's proof, where it belongs.

The existing test, which imports the module and asserts the names of its jobs, schedules and sensor,
stays: the command proves that the module loads, the names prove what it holds.

## Risks / Trade-offs

- The `behavior` gate grows by one subprocess; the command refused the current module in about two
  seconds of wall time on the development host.
- The command is superseded upstream; see D2 for where its removal would surface.
