# Design: State That a Proof Gate Must Be Satisfiable on Both CI Runners

## Context

`.github/workflows/ci.yml` runs `ethos prove --host --execute --full` on `ubuntu-24.04-arm`
and on `macos-latest`. A gate declared in `.ethos/profile.toml` runs on whichever runner runs
the proof; ETHOS has no host condition, and a gate's exit code is its whole verdict. The
lockdown of 2027-01-01 met this limit: a Docker-dependent gate failed on the macOS runner.

## Goals / Non-Goals

- Goal: a contributor adding or changing a proof gate reads in CONTRIBUTING that the gate
  runs on both CI runners and must be satisfiable on both.
- Non-goal: a check that enforces the rule; the runner capabilities differ per service and no
  carrier can tell in general whether a command is satisfiable on a runner.

## Decisions

- **A paragraph in "Check a change", after the CI projection paragraph.** That section lists
  what a check proves and owns the generated workflow note; the rule follows the same reader
  journey as the `.github/workflows/ci.yml` note.
- **Cite DR-0111.** The decision record carries the evidence (run ids, the gate failure, the
  ETHOS contract); CONTRIBUTING states the rule and points to it.

## Risks / Trade-offs

- A contributor still has to know what each runner provides; the rule names the example of a
  running Docker daemon.

## Migration Plan

None: documentation text only.

## Survey

`tool-survey` lists the installed Skills and tools; none covers this repository's contributor
guide, so the change edits CONTRIBUTING in place.
