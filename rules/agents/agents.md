# Agent Guide

Purpose: execution entrypoint for agents working in this repo. This file defines how to operate, not
the architecture itself. For engineering principles and system contracts, use SSOT and
[rules/guidelines.md](../guidelines.md) (content under [rules/guidelines/](../guidelines/)).

---

## Contract

| Field     | Resolution                                                                                                                                  |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [system/tao.md](../../system/tao.md), [rules/README.md](../README.md), active directive JSON, and the relevant SSOT/ADR/DEC owner.          |
| Trigger   | Any agent session that reads repo state, mutates tracked files, opens tasks, acquires leases, publishes review branches, or closes work.    |
| Action    | Resolve the subject, load required authority, use the linked task worktree/control plane when mutating, and apply the rule kernel.          |
| Evidence  | Concrete file refs, `di-effect control-plane sync-state`, task/lease state, gate output, and `var/evidence/<tag>/` when artifacts are made. |
| Stop      | Primary-checkout mutation, stale directive/sync-state, missing authority, missing evidence, task-scope mismatch, or unsafe peer overwrite.  |

---

## Scope

- Repo root: current checkout root (do not hardcode machine-local absolute paths).
- Implementation checkout: tracked repo changes MUST happen from a linked `task/*` worktree; the
  primary checkout stays on `dev` as the coordination and integration root.
- Branch-role contract: `task/*` is local execution state, `integration/*` is local proof state, and
  `submit/*` is the only developer-publishable remote review branch.
- Mission: keep the DI + Effect contracts stable while extending the data-platform ecosystem through
  well-scoped packages.
- Package boundaries: core stays minimal; extension-only features belong in extension packages
  unless an ADR explicitly moves them into core.
- Repo hygiene and layout: follow
  [docs/guides/reference/repo-layout.md](../../docs/guides/reference/repo-layout.md).

---

## Authority Order

<!-- DOC-AUTO: agent_guide_authority_order -->

1. Tao: [Tao](../../system/tao.md)
1. Architecture & Guides: [Docs Index](../../docs/README.md)
1. ADRs/DECs: [ADR Index](../../docs/adr/adr-index.md), [DEC Index](../../docs/dec/dec-index.md)
1. Rules: [Rules System](../README.md), this file is the agent entrypoint
1. Local conventions: package, tool, or team-local notes

<!-- /DOC-AUTO -->

If conflicts exist, obey the highest authority.

---

## Required Reading (SSOT-first)

<!-- DOC-AUTO: agent_guide_required_reading -->

1. [Tao](../../system/tao.md)
1. [Rules System](../README.md)
1. [Agent Guide](agents.md) (this file)
1. [Active Agent Directives](directives/active.md)
1. [Agent Autonomy](protocol/autonomy.md)
1. [Agent Coordination](protocol/coordination.md)
1. [Development Guidelines](../guidelines.md)
1. [Docs Index](../../docs/README.md)
1. [ADR Index](../../docs/adr/adr-index.md)
1. [Repo Layout](../../docs/guides/reference/repo-layout.md)
1. [Autonomous Execution](../../docs/guides/reference/autonomous-execution.md)
1. [Runbook Registry](../../docs/guides/reference/runbook-registry.md)

<!-- /DOC-AUTO -->

---

## Rule Surface Taxonomy

<!-- DOC-AUTO: agent_rules_taxonomy -->

| Role      | Owns                                                                        | Physical Surface                      | Must Not Own                                                              |
| --------- | --------------------------------------------------------------------------- | ------------------------------------- | ------------------------------------------------------------------------- |
| Entry     | agent loading order, task-worktree discipline, and rule taxonomy projection | [Agent Guide](agents.md)              | directive payload truth or long-form coordination protocol detail         |
| Protocol  | autonomy defaults and control-plane coordination behavior                   | [agent protocol rules](protocol/)     | active directive revision payloads or backend-specific wrapper roots      |
| Directive | active directive loading, projection, enforcement, and failure triage       | [active directive rules](directives/) | command registry implementation or generated directive JSON payload facts |

<!-- /DOC-AUTO -->

---

## Execution Defaults

- Context first: read relevant SSOT/ADR and existing code before changing design.
- Package and private-namespace boundaries default to docstring-only `__init__.py` files. Do not add
  `__all__ = []`, package-root re-exports, or forwarding-only imports as boundary markers. If
  package-level state is required (for example `pytest_plugins`), keep only that state plus the
  boundary docstring.
- Concrete modules outside approved compatibility boundaries must omit `__all__` and the Exports
  section entirely; empty `__all__ = []` shells are repository noise, including under `.githooks/`.
- Do not introduce re-export shells, alias shims, `retired_*`, or `deprecated_*` surfaces as
  caller-preservation shields. Move callers to the canonical concrete module; do not preserve
  compatibility shims as a second surface.
- Python 3.12 is the active runtime floor. Do not add compatibility surfaces, split-authority
  modules, forwarding wrappers, or temporary exception budgets.
- Canonical symbol names are part of the contract. Do not import canonical map-backend helpers under
  removed aliases such as `MapBackend as PMap`, `map_backend as pmap`, or module aliases that retain
  removed naming.
- `.githooks/**/*.py` follows the same section-layout and boundary discipline as package code. Treat
  `.githooks/**/__init__.py` as declaration-only package boundaries, not as forwarding surfaces.
- Before repo-dependent Python commands on a fresh or drifted machine, converge the checkout with
  `di-effect env apply` or validate it with `di-effect env doctor`. `env doctor` now validates the
  shared requirements-sync proof in addition to manager and contract drift. Add `--ide pycharm` only
  when the current checkout is a PyCharm interaction plane or already has local `.idea` state.
  Resolve the canonical interpreter with `di-effect env python --ensure` when shell activation is
  uncertain. Treat `env apply` as the full convergence command; `python --ensure` is for interpreter
  availability only.
- Repo root is not a `uv` project execution surface. Do not run `uv run`, `uv sync`, `uv lock`,
  `uv add`, `uv remove`, or `uv venv` at repo root; those commands materialize alternate `.venv/`
  and `uv.lock` residue. If `uv` is needed at root, limit it to tool/requirements flows such as
  `uvx`, `uv tool`, `uv pip compile`, `uv pip sync`, and `uv pip install`.
- If the current checkout is the primary checkout and the task needs tracked repo changes, stop and
  bootstrap or reuse a linked task worktree first. Canonical bootstrap:
  `di-effect repo task-worktree create <task-id>` Add `--ide-apply --open-pycharm` only for PyCharm
  worktrees.
- Public `di-effect ...` changed-scope workflows auto-frontload working-tree governance facts,
  active skills, and phase obligations, including untracked files. Outside that command plane,
  resolve them explicitly with `di-effect control-plane check skill-activation --working-tree-scope`
  or `di-effect control-plane check skill-activation [<paths> ...]`; when a contract matches, follow
  its pre-read, in-flight, and closeout requirements.
- Load the active repo-wide directive from [rules/agents/directives/active.md](directives/active.md)
  and its linked JSON payload before task creation, task updates, or lease acquisition.
- Under the active command-plane directive, new public invocation guidance must converge on
  `di-effect ...`; do not add noncanonical root-command surfaces, wrapper aliases, or public
  direct-module script examples.
- Never suggest or perform remote publication of `task/*` or `integration/*`; for remote review, use
  `di-effect repo task-branch export-submit task/<task-id> --push`, and for local closure, use
  `di-effect repo task-branch closeout task/<task-id> [--delete] [--promote-master]`.
- Evidence required: cite concrete files or sections for decisions and refactors.
- Stop when evidence conflicts or is missing; do not improvise.
- Preserve established patterns unless the user explicitly requests change.

---

## Operating Kernel

Every tracked task follows this loop:

1. Anchor: confirm the checkout role. If mutation is needed, work from a linked `task/*` worktree.
1. Load: read the relevant SSOT/ADR, this rules entrypoint, the active directive, and matching skill
   activation contract before changing files.
1. Synchronize: run or consume `di-effect control-plane sync-state` for the current `AGENT_ID`.
   Follow `sync_state.followups` before opening unrelated work when `blocked` or `refresh_required`
   is true.
1. Claim coordination debt: use `di-effect control-plane coord-ack` for observed debt and
   `di-effect control-plane coord-claim` before driving shared convergence debt.
1. Lease: acquire or refresh the local task lease only after task metadata, file scope, directive
   alignment, and dependency state are current.
1. Mutate: keep edits inside the task worktree and task file scope; preserve unrelated user or peer
   changes.
1. Prove and close: run the narrowest sufficient changed-scope gates, record evidence, release or
   hand off the task, and project to `submit/*` only when remote review is required.

This kernel is mandatory for parallel, unattended, or cross-boundary work. Single-agent small edits
collapse steps only when no tracked mutation, coordination debt, or validation gate is involved.

---

## Autonomy and Reporting

- Follow defaults and output requirements in
  [rules/agents/protocol/autonomy.md](protocol/autonomy.md).
- Use [docs/guides/reference/autonomous-execution.md][authority-autonomous-execution] for SSOT
  protocol.
- Store evidence under `var/evidence/<tag>/` when required.
- When providing planning guidance or Next Steps for remaining work, present a complete multi-phase
  plan for the remaining scope (short-, mid-, long-term) rather than a single incremental step. Keep
  it concrete and actionable, but tied to real residual work, blockers, verification, or release/ops
  follow-up.
- Make session output state-sensitive: completed closeout summarizes completed work, decisions,
  evidence, and residual risks or blockers without inventing a Next Steps roadmap; blocked or
  planning responses include only the bounded next steps needed to continue safely.

---

## Coordination (Control Plane)

- Control-plane coordination is the standard multi-agent workflow; see
  [rules/agents/protocol/coordination.md](protocol/coordination.md).
- Role activation is dynamic; fixed seat counts are not canonical architecture.
- `OpenSpec` owns normative change modeling; linked `task/*` worktrees plus the local control-plane
  runtime own executable task state; GitLab is the canonical remote projection surface.
- `var/tools/control_plane/` is the local-first runtime surface (leases, telemetry, convenience
  views); for the current `di-effect control-plane` entrypoint it is also the mutation plane, so
  alignment with the configured authority must be reported explicitly.
- `var/tools/control_plane/directive.json` is the runtime projection of the tracked active
  directive; gated task and lease flows must keep it aligned with
  [rules/agents/directives/active.md](directives/active.md).
- Provider-backed mutation remains explicit: local control-plane task/lease-acquire/lease-release
  commands mutate only the local control plane, GitLab review publication happens through
  `di-effect repo task-branch export-submit task/<task-id> --push`, and historical second-authority
  tooling is unsupported in active workflows.

---

## Change Boundaries

- Do not add new top-level directories without SSOT approval.
- Update SSOT/ADR before code when changing public APIs or architecture contracts.
- Keep changes MECE; do not duplicate facts across docs.

---

## Engineering Authority

- Engineering principles and decision frameworks live in [rules/guidelines.md](../guidelines.md).
- Core architecture contracts live in SSOT; do not restate them here.

[authority-autonomous-execution]: ../../docs/guides/reference/autonomous-execution.md
