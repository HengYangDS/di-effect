# Design: Guard section-governance CLI config surface

______________________________________________________________________

## Context

`check_section_governance` sits inside the proof lane and also remains directly runnable by
operators. The command already depends on the shared CLI adapter, which reserves `--config` for the
runtime config contract used across governed scripts. Reusing `--config` for the script's policy
file created one avoidable collision at the CLI surface.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- preserve the shared CLI runtime-config contract without changing its meaning
- keep the section-governance policy path configurable through a clear business-specific flag
- make `--help` rendering and proof-lane composition deterministic for humans and agents

**Non-Goals:**

- redesign section-governance policy loading or config precedence
- introduce a second parser layer or special-case wrapper around Typer

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - the shared CLI config adapter in `di_effect_tooling.cli.config`
  - the repo-local proof lane entrypoint `python -m scripts.run.run_policy --mode fast --changed-only`

- Rejected parallel workflow:

  - removing the shared `--config` flag from this script was rejected because it would fork the
    governed CLI surface instead of fixing the local collision

______________________________________________________________________

## Decisions

- Rename the script-local policy path flag to `--policy-config` and leave shared `--config`
  semantics unchanged.
- Keep `SectionGovernanceOptions.config` as the normalized downstream field so the fix stays local
  to CLI parsing instead of rippling through runtime logic.
- Route the invariant to `proof-lane-execution` because the failure was CLI composition inside a
  governed proof step, not a change to section-governance policy semantics.
- Add a regression on `--help` so duplicate-parameter warnings become a stable proof artifact.

______________________________________________________________________

## Risks / Trade-offs

- Risk: existing local callers may still pass the policy path through `--config`.
  Mitigation: the shared `--config` meaning remains canonical, and `--help` now exposes the
  distinct policy flag explicitly.

______________________________________________________________________

## Migration Plan

- keep direct and policy-lane invocation on the shared CLI adapter
- switch section-governance policy-path callers to `--policy-config`
- prove the new surface through targeted unit coverage, OpenSpec validation, and the fast
  changed-only policy lane

______________________________________________________________________

## Open Questions

- None.
