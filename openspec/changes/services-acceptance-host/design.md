# Design: The Service Tests Leave the Full Proof

## Context

`services-acceptance` was declared a proof gate on 2027-01-01. The same day, dev run 53125912544
and main run 53128708377 on `1f7ab2157` passed `verify (ubuntu-24.04-arm)` and failed
`verify (macos-latest)` with `gate_failed:services-acceptance` and
`gate_execution_not_proven:services-acceptance`; the gate exited 1 after 6.87 seconds. The
macOS GitHub runner has no Docker daemon. The proof's gate set is one declaration in
`.ethos/profile.toml` and `ethos prove --host` runs it on every host.

## Goals / Non-Goals

- Goal: the full proof passes on both CI runners again and carries no gate a runner cannot satisfy.
- Goal: the default service tests still run on a cadence on the host that has Docker.
- Non-goal: the opt-in service test paths, which stay manual.

## Decisions

- **Remove the gate rather than skip it on a host without Docker.** ETHOS classifies a gate by
  its exit code alone: 0 passes, anything else fails, and no gate outcome is "not applicable".
  A session that exited 0 when Docker is absent would report the service tests as proven
  without running them, which the repository's own rule against a silent skip forbids.
- **No host condition exists to declare.** The ETHOS 0.3.0-beta.3 gate contract has no host or
  capability field, and the profile is one file for every host. Making the gate conditional
  needs a change in ETHOS itself; until then the gate set is common to all hosts.
- **A weekly scheduled check on the owner's host.** The owner's host has the Docker daemon the
  service tests need, and the service tests need Compose stacks that start in minutes. The
  check runs the `services` Nox session over its default paths on the host and reports a
  failure to the owner; it is an app scheduled task, not a repository file.
- **DR-0111 supersedes DR-0110.** DR-0110's revisit condition, "when CI runs the proof", is
  already true: both runners run the full proof. DR-0111 records that fact and the replacement.

## Risks / Trade-offs

- A regression in the service tests is now found by the weekly check rather than on every
  landing. The check runs every seven days, so a regression can land before the next run.
- The scheduled check runs only while the app is open and the host is awake; a missed run waits
  for the next launch.
- Reverting removes the gate's evidence from the proof; the `services` session run before the
  archive remains in local evidence.

## Migration Plan

Remove the gate, its test, the requirement and the documentation note; mark DR-0110 superseded
and add DR-0111. No data or interface migrates.

## Survey

`tool-survey` lists the installed Skills and tools; none covers this repository's proof gate
declaration or scheduled test check, so the change reuses the existing Nox session and the
app's scheduled task.
