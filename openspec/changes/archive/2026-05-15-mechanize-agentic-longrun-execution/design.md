# Design: mechanize-agentic-longrun-execution

---

## Context

Documentation evidence:

- `docs/operations/agentic-workspace.md` states that chats are executors, not state stores, and
  that source of truth must live outside chat.
- `openspec/specs/agent-surface-contracts/spec.md` requires transition coordination objects and
  bounded capsule layers for agent work.
- `openspec/specs/agent-telemetry/spec.md` already defines heartbeat and structured telemetry as
  coordination signals.

Code evidence:

- `di_effect_tooling.repo.autonomy.runtime.single_agent` writes a current single-agent cycle report
  and JSONL event under `var/artifacts/autonomy`.
- `di_effect_tooling.repo.transition_packs.profile_flow.workcell.cli` exposes compact transition
  workcells for agent and human handoff.
- The command-plane registry already owns `repo.autonomy.single-agent` and the transition pack
  commands.

---

## Decisions

- Place the new command under `di_effect_tooling.repo.autonomy.longrun`, not under transition pack
  internals. Long-run execution is an agentic operating mode; transition workcells remain the
  bounded domain context it may reference.
- Persist only compact checkpoints and JSONL events. Large logs, full transcripts, and detailed
  evidence stay referenced by path.
- Make the command deterministic and side-effect bounded: it may write the checkpoint and event row,
  but it must not execute proof commands, providers, subprocesses, mutations, rollback, or branch
  operations.
- Model phases as explicit rows with `id`, `title`, `status`, `evidence_refs`, and `next_action`.
  This keeps context compact while still supporting automatic next-phase selection.
- Support both `--phase` and repeated `--complete-phase` inputs so a running agent can mark phase
  closure and immediately generate the next action card in one command.
- Register the command through the command-plane registry extension instead of adding wrapper
  entrypoints.

---

## Artifact Shape

Default artifacts:

- latest checkpoint: `var/artifacts/autonomy/longrun/latest_checkpoint.json`
- event stream: `var/artifacts/autonomy/longrun/events.jsonl`

Checkpoint fields:

- `schema_version`
- `status`
- `profile`
- `goal`
- `generated_at`
- `active_phase_id`
- `completed_phase_count`
- `phase_count`
- `phases`
- `evidence_refs`
- `next_action`
- `resume_command`
- `policy`

---

## Risks / Trade-offs

- This does not replace a scheduler. It makes the chat-driven executor resumable and auditable now,
  while leaving Temporal or containerized automation as later runtime shells.
- The command does not execute the next phase. The acting agent still performs implementation and
  verification with normal tools, then records the next checkpoint.
- The phase model is intentionally small. Richer role assignment, leases, and parallel worker plans
  can layer on later by referencing the same checkpoint artifact rather than changing the base
  contract.
