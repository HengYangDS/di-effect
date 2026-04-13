# Agent Guide

Purpose: execution entrypoint for agents working in this repo. This file defines how to operate, not
the architecture itself. For engineering principles and system contracts, use SSOT and
[rules/guidelines.md](../guidelines.md) (content under [rules/guidelines/](../guidelines/)).

---

## Scope

- Repo root: current checkout root (do not hardcode machine-local absolute paths).
- Implementation checkout: tracked repo changes MUST happen from a linked `task/*` worktree; the
  primary checkout stays on `dev` as the coordination and integration root.
- Branch-role contract: `task/*` is local execution state, `integration/*` is local proof state,
  and `submit/*` is the only developer-publishable remote review branch.
- Mission: keep the DI + Effect contracts stable while extending the data-platform ecosystem through
  well-scoped packages.
- Package boundaries: core stays minimal; extension-only features belong in extension packages
  unless an ADR explicitly moves them into core.
- Repo hygiene and layout: follow
  [docs/guides/reference/repo-layout.md](../../docs/guides/reference/repo-layout.md).

---

## Authority Order

1. Architecture & Guides: [Docs Index](../../docs/README.md)
1. ADRs: [ADR Index](../../docs/adr/adr-index.md)
1. Rules: [rules/README.md](../README.md) (this file is the agent entrypoint)
1. Local conventions

If conflicts exist, obey the highest authority.

---

## Required Reading (SSOT-first)

1. [rules/README.md](../README.md)
1. [rules/agents/agents.md](./agents.md) (this file)
1. [rules/agents/autonomy.md](./autonomy.md)
1. [rules/agents/coordination.md](./coordination.md)
1. [rules/guidelines.md](../guidelines.md)
1. [docs/README.md](../../docs/README.md)
1. [docs/adr/adr-index.md](../../docs/adr/adr-index.md)
1. [docs/guides/reference/repo-layout.md](../../docs/guides/reference/repo-layout.md)
1. [docs/guides/reference/autonomous-execution.md](../../docs/guides/reference/autonomous-execution.md)
1. [docs/guides/reference/runbook-registry.md](../../docs/guides/reference/runbook-registry.md)

---

## Execution Baselines

- Baseline first: read relevant SSOT/ADR and existing code before changing design.
- Before repo-dependent Python commands on a fresh or drifted machine, converge the checkout with
  `python -m di_effect_cli.doctor env apply` or validate it with
  `python -m di_effect_cli.doctor env doctor`.
  `env doctor` now validates the shared requirements-sync proof in addition to manager and
  contract drift.
  Add `--ide pycharm` only when the current checkout is a PyCharm interaction plane or already has
  local `.idea` state.
  Resolve the canonical interpreter with `python -m di_effect_cli.doctor env python --ensure`
  when shell activation is uncertain. Treat `env apply` as the full convergence command;
  `python --ensure` is for interpreter availability only.
- If the current checkout is the primary checkout and the task needs tracked repo changes, stop and
  bootstrap or reuse a linked task worktree first. Canonical bootstrap:
  `python -m scripts.git.create_task_worktree <task-id>`
  Add `--ide-apply --open-pycharm` only for PyCharm worktrees.
- Never suggest or perform remote publication of `task/*` or `integration/*`; for remote review,
  use `python -m scripts.git.export_submit_branch task/<task-id> --push`, and for local closure,
  use `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.
- Evidence required: cite concrete files or sections for decisions and refactors.
- Stop when evidence conflicts or is missing; do not improvise.
- Preserve established patterns unless the user explicitly requests change.

---

## Autonomy and Reporting

- Follow defaults and output requirements in [rules/agents/autonomy.md](./autonomy.md).
- Use
  [docs/guides/reference/autonomous-execution.md](../../docs/guides/reference/autonomous-execution.md)
  for SSOT protocol.
- Store evidence under `var/evidence/<tag>/` when required.
- When providing planning guidance or Next Steps, present a complete multi-phase plan for the
  remaining scope (short-, mid-, long-term) rather than a single incremental step. Keep it concrete
  and actionable, but holistic (dependencies, sequencing, and validation).
- Ensure each response includes a comprehensive Next Steps section, even if work is complete; cover
  verification, follow-on improvements, and release/ops considerations where relevant.

---

## Coordination (Control Plane)

- Control-plane coordination is the standard multi-agent workflow; see
  [rules/agents/coordination.md](./coordination.md).
- Seat model: 1 Human + 1 Coordinator + 6 Core worker seats + 2 Expansion worker seats.
- `OpenSpec` owns normative change modeling; `YouTrack` is the policy target for executable task
  state.
- `var/tools/agents/` is the local-first runtime surface (leases, telemetry, convenience views);
  for the current `python -m di_effect_cli.agents.cli` entrypoint it is also the mutation plane,
  so alignment with the configured authority must be reported explicitly.
- Provider-backed mutation remains explicit: use the tracked work-tracking scripts when projecting
  local runtime state into `YouTrack`. `python -m di_effect_cli.agents.cli project` is the tracked
  explicit projection surface; the other everyday `agents` task/claim/release commands still do not
  implicitly call provider adapters.

---

## Change Boundaries

- Do not add new top-level directories without SSOT approval.
- Update SSOT/ADR before code when changing public APIs or architecture contracts.
- Keep changes MECE; avoid duplicating facts across docs.

---

## Engineering Guidance

- Engineering principles and decision frameworks live in [rules/guidelines.md](../guidelines.md).
- Core architecture contracts live in SSOT; do not restate them here.
