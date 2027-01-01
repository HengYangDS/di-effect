---
subject: di-effect:decision:services-acceptance-host
role: decision
state: canonical
decision_id: DR-0111
decision_status: accepted
date: 2027-01-01
relations:
  current_owner: ../../openspec/specs/repository-checks/spec.md
  supersedes: DR-0110
---

# DR-0111: The Service Tests Run in a Weekly Host Check, Not the Full Proof

## Context

DR-0110 added the `services-acceptance` gate to the full proof on 2027-01-01 and was
published in `1f7ab2157`. The GitHub CI workflow runs the full proof on both its runners,
`ubuntu-24.04-arm` and `macos-latest`. The dev run 53125912544 and the main run 53128708377 of
that commit passed on `ubuntu-24.04-arm` and failed on `macos-latest`: the proof reported
`gate_failed:services-acceptance` and `gate_execution_not_proven:services-acceptance`, and the
gate exited 1 after 6.87 seconds because the macOS GitHub runner has no Docker daemon.

The ETHOS 0.3.0-beta.3 gate contract has no host or capability condition: a gate declared in
`.ethos/profile.toml` joins the proof's gate set on every host, and its verdict is its exit
code alone, with no not-applicable outcome. A profile cannot keep the gate on one runner and
drop it on the other.

## Decision

**The full proof does not run the service tests; the owner's host runs the default service
tests in the weekly scheduled task `services-tests-weekly`.**

- The `services-acceptance` gate, its unit test and the `repository-checks` requirement are
  removed, so the proof passes on both CI runners again.
- The scheduled task runs every Sunday at 10:00 on the owner's host, where the Docker daemon
  exists, through the host queue with the services Nox session over its default paths. It
  reports one line when the run passes and the failing tests with their log lines when it does
  not. The owner created it on 2027-01-01 with the approval 「按照你的建议」 for wiring the
  service tests into a periodic check or the proof.
- The service tests remain runnable by hand through the services Nox session; the opt-in paths stay
  manual.

## Alternatives Rejected

- **Keeping the gate and skipping when Docker is absent.** A gate that exits 0 without
  starting the stacks would report the service tests as proven; ETHOS has no distinct
  not-applicable outcome, and a silent skip is not a check.
- **Removing `macos-latest` from the CI runners.** It would silence the macOS verification of
  every other gate.
- **Changing ETHOS to make a gate host-conditional.** That is a change to the ETHOS product,
  not to this repository; it is recorded as a possible follow-up, not part of this decision.

## Consequences and Boundary

The service tests are checked once a week instead of on every landing, and only while the
owner's app is open and the host is awake. A regression can land before the next run. The
Change `services-acceptance-host` removes the gate declaration, the test, the requirement and
the documentation notes, marks DR-0110 superseded and records this decision. Out of scope and
unproved: the opt-in service test paths, the service tests in CI, and the first scheduled run
of the new task.

## Evidence and Revisit

The CI runs of 2027-01-01 on `1f7ab2157` show the failure on `macos-latest` and the pass on
`ubuntu-24.04-arm`. The proof on dev and main after this change is the evidence that the
runners pass again. The first run of `services-tests-weekly` is the evidence for the scheduled
check.

Revisit when ETHOS can make a gate depend on a host capability, or when the macOS runner has a
Docker daemon the service tests can use.
