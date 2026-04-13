# Design: Surface Local Control Plane Mode

______________________________________________________________________

## Context

The work-tracking policy now points the authoritative execution plane at `youtrack`, while the
local `agents` CLI continues to derive and mutate runtime state from the legacy local transition log
and related lease files. That split is acceptable for local-first execution, but it becomes unsafe
when the CLI does not say so explicitly.

This change also touches the multi-worktree landing model. The repository already uses
`integration/dev` as the dedicated replay worktree for finished task branches, but the guidance
needs to make that role explicit so users do not treat it like a normal feature branch.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Expose mutation plane, authority plane, and provider readiness in the main `agents` runtime
  surfaces.
- Keep the new reporting local-first and zero-network.
- Clarify the operational role of `integration/dev` in tracked docs.

**Non-Goals:**

- Implement direct `YouTrack` mutation for `task`, `claim`, `release`, or `note`.
- Change branch-promotion mechanics or replay semantics.
- Redesign the seat model or provider policy.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change`
  - `openspec instructions <artifact> --change`

- Repo-local extensions retained:

  - `python -m di_effect_cli.agents.cli` as a local-first runtime over `var/tools/agents/*`
  - `python -m scripts.git.integrate_task_branch` plus the sibling `integration/dev` worktree

- Rejected parallel workflow:

  - Treating local CLI state as if it already implied `YouTrack` mutation. This was rejected
    because it invents external authority without a provider-backed write path.

______________________________________________________________________

## Decisions

- Add one reusable `execution_mode` helper so `board`, `status`, and `doctor` all describe the same
  mutation-plane vs authority-plane split.
- Keep provider checks local and policy/env-based; do not add network probes or provider writes to
  these runtime surfaces.
- Update rules to keep `YouTrack` as policy authority while admitting that the current local CLI
  still mutates local state directly.
- Clarify `integration/dev` as the serialized landing zone that protects the primary `dev`
  checkout from reset/cherry-pick replay activity.

______________________________________________________________________

## Risks / Trade-offs

- Risk: users may expect actual provider sync after seeing authority warnings.
  Mitigation: the warnings explicitly say task CRUD, claims, releases, and notes remain local for
  this entrypoint.
- Risk: the docs could be read as weakening the single-master policy.
  Mitigation: wording keeps `YouTrack` as the policy authority and only clarifies the current local
  mutation path.
- Risk: future provider-backed mutation will need to revise the reporting copy.
  Mitigation: the behavior is centralized in one helper instead of duplicated across surfaces.

______________________________________________________________________

## Migration Plan

- Land the reporting helper and surface wiring in `di_effect_cli.agents`.
- Update the tracked coordination and worktree guidance to remove the current ambiguity.
- When provider-backed mutation exists, replace the helper summary/warnings rather than reverting
  docs piecemeal.

______________________________________________________________________

## Open Questions

- Should provider-backed `task.add/update/move` live directly inside `di_effect_cli.agents.cli`, or
  remain a separate projection/mirror step?
- Should claim/note lifecycle ever be represented in `YouTrack`, or stay local by design?
