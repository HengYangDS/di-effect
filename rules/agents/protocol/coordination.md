# Agent Coordination (Control Plane)

Purpose: define the durable local-first orchestration protocol for multi-agent work when Human
interacts in the IDE, `OpenSpec` owns normative change modeling, the local control plane owns
executable task state, and GitLab is the canonical remote projection surface.

---

## Contract

| Field     | Resolution                                                                                                                                                                                                                                                        |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [ADR-039](../../../docs/decisions/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md), [DEC-009](../../../docs/decisions/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md), directives. |
| Trigger   | Multi-agent work, tracked task mutation, lease acquisition/release, handoff, conflict arbitration, or remote review projection.                                                                                                                                   |
| Action    | Preserve `OpenSpec -> local control_plane/worktree -> GitLab projection`; use one coordinator, dynamic workers, leases, and Chronicle.                                                                                                                            |
| Evidence  | `var/system/chronicle.jsonl`, `var/tools/control_plane/`, task/lease records, `sync-state`, gate output, and optional `submit/*` refs.                                                                                                                            |
| Stop      | Stale sync-state, unread blocking debt, non-reclaimable live claim, missing task scope, missing evidence, or unsafe same-surface merge.                                                                                                                           |

---

## Goals

- Keep a single orchestration owner (`coordinator`) and prevent parallel PM/control loops.
- Preserve `OpenSpec -> local control_plane/worktree -> GitLab projection -> knowledge/archive`
  ordering.
- Use dynamic role activation instead of fixed seat counts.
- Preserve durable auditability without promoting remote projections into pseudo-SSOT.

---

## Invariants

- Human interacts through IDE Agent surfaces.
- `OpenSpec` change modeling happens before tracked execution work begins.
- Linked `task/*` worktrees are the canonical local mutation substrate.
- Tracked directives under [Active Agent Directives](../directives/active.md) and
  `docs/_meta/agent_directives/*.json` are normative; runtime
  `var/tools/control_plane/directive.json` is only their local projection.
- `var/tools/control_plane/*` is the local runtime coordination surface for leases, telemetry,
  generated board views, and explicit task lifecycle state.
- GitLab is the canonical remote projection surface for review, CI, merge, and rebuild.
- Historical second-authority surfaces are unsupported; they are never canonical active workflow
  authority.
- Provider-backed projection stays opt-in and explicit. Local task/lease-acquire/lease-release
  commands must not pretend they mutated remote systems.
- `board.md` is a generated local view and can be rebuilt at any time.
- `leases/*.lock` are local leases; at most one active lease per task id.
- Same-checkout process presence is diagnostic only. A blocking local writer is a non-stale
  control-plane lease bound to the checkout root, and cleanup/takeover must never terminate another
  app-server, IDE, terminal, or chat process.

---

## Control-Plane Ordering

1. Human intent enters through IDE chat.
1. `coordinator` translates intent into `OpenSpec` change artifacts.
1. Coordinator creates or reuses a linked `task/*` worktree for tracked repo mutation.
1. Coordinator or worker runtime projects the active tracked directive into
   `var/tools/control_plane/`.
1. Coordinator activates only the worker roles actually needed for the change.
1. Workers acquire leases for local control-plane tasks and produce their closure artifacts in the
   task worktree.
1. GitLab projection happens only when remote review, CI, or merge is needed, via `submit/*`.
1. After verification and knowledge closure, coordinator archives the `OpenSpec` change and closes
   local control-plane tasks.

---

## Runtime Loop

Each active agent session uses this coordination loop:

1. Set one stable `AGENT_ID` and pass `--agent <id>` when the environment cannot preserve it.
1. Call `di-effect control-plane sync-state` before planning, mutation, lease acquisition, handoff,
   commit, or projection.
1. If `sync_state.blocked` or `sync_state.refresh_required` is true, follow the returned
   `sync_state.followups` first. Read-only curiosity must not bypass this preflight for subsequent
   mutation.
1. Use `di-effect control-plane observe` only to acknowledge actually consumed updates; do not let
   read-only `status`, `doctor`, `board`, or `focus` advance observation.
1. Use `di-effect control-plane coord-ack` to close observation debt and
   `di-effect control-plane coord-claim` before owning shared convergence debt.
1. Use `di-effect control-plane focus --agent <id>` to choose the next task when no coordinator
   assignment is more specific. Coordination debt implicated in the candidate outranks unrelated
   higher-score work.
1. Acquire or refresh the lease only after the task's files, dependencies, role, directive metadata,
   and start contract are valid.
1. During long work, pulse progress with phase, summary, next step, blockers, owned paths, and
   evidence refs rather than relying on chat history.
1. When peer work changes the same semantic surface, classify it by the active directive's
   collaboration-arbitration contract. Accept and integrate compatible higher-authority directions
   without Human arbitration; escalate only for the directive-defined stop conditions.
1. On exit, release, hand off, or close the lease with evidence refs. Do not leave coordination debt
   visible only in prose.

---

## Role Model

There is no fixed seat count. The canonical shape is:

- one Human
- one `coordinator`
- zero or more activated worker roles

### Coordinator

The coordinator is the sole orchestration center. It handles:

- intake: receive Human intent from IDE chat
- clarify: refine scope, priority, and acceptance criteria
- model: create or update `OpenSpec` change artifacts
- activate: choose the minimal worker role set needed for the change
- dispatch: open local control-plane tasks with dependency ordering
- gate: verify each role's closure artifact before unblocking dependents
- project: export `submit/*` branches when remote review is required
- synthesize: aggregate evidence, run verify/archive closure, and report result to Human

The coordinator does not own professional closure artifacts; it owns orchestration only.

### Worker Roles

| Role        | Closure artifact                               | Primary surface              | Not responsible for          |
| ----------- | ---------------------------------------------- | ---------------------------- | ---------------------------- |
| `spec`      | proposal/tasks/spec delta                      | OpenSpec                     | implementation               |
| `design`    | design note, ADR/DEC delta, boundary decisions | OpenSpec                     | implementation, release      |
| `build`     | code/config patch set                          | task worktree                | spec authority, final verify |
| `verify`    | test evidence and acceptance verdict           | local gates / CI evidence    | implementation               |
| `ship`      | `submit/*` branch, MR, pipeline, merge linkage | GitLab                       | runtime verification         |
| `knowledge` | docs/catalog/runbook updates                   | docs / registry surfaces     | orchestration                |
| `guard`     | risk / policy / compliance verdict             | local control plane evidence | implementation               |
| `run`       | runtime smoke / operational evidence           | local runtime evidence       | architecture decisions       |

### Activation Rules

- Small change: activate only the minimal set, usually `spec`, `build`, `verify`, `knowledge`.
- Standard change: activate the set needed by scope and dependency edges.
- Cross-boundary or risky change: add `design`, `guard`, and/or `run`.
- Remote review needed: add `ship`.

---

## OpenSpec -> Local Control Plane -> GitLab Projection

When an `OpenSpec` change becomes executable-ready:

1. Coordinator creates or refreshes the linked `task/*` worktree.
1. Coordinator materializes local role-scoped tasks in the control plane.
1. Each task carries:

   - `task_id`
   - `role`
   - `depends_on`
   - expected closure artifact
   - evidence references

1. Workers acquire leases only for matching-role tasks.
1. Local execution remains local until explicit projection is required.
1. When remote review is needed, export the current task branch through:

   - `di-effect repo task-branch export-submit task/<task-id> --push`

1. Local task closure remains authoritative; GitLab is the review/merge projection, not the local
   execution truth.

Compatibility-provider note:

- Compatibility-provider residue is inspection/deletion-only and must not be reactivated as workflow
  authority.
- Cleanup or evidence-only handling must not change the canonical ordering above.

---

## Lease Contract

### Lease Conditions

- Task exists in local control-plane state with matching role.
- Worker heartbeat acknowledges the current directive revision before lease acquisition proceeds.
- All `depends_on` tasks are completed or explicitly waived by coordinator.
- Worker holds at most `max_leases` concurrent tasks unless coordinator overrides.

### Delivery Conditions

- Worker produces the closure artifact defined for the role.
- Worker records artifact references in local task/evidence state.
- When GitLab projection is active, worker records the `submit/*` branch and MR/pipeline links.
- Worker marks the task done only after artifact references exist.
- Done evidence must be machine-followable: repo-relative paths, event ids, command logs, gate
  results, branch names, or provider links. Chat-only summaries are not closure artifacts.

### Escalation

- If a worker cannot complete, it must notify coordinator with reason and evidence.
- Coordinator can reassign, split, defer, or escalate to Human.

### WIP Limits

- Default `max_leases = 1` per role per active change.
- Coordinator can raise the limit only for independent, non-overlapping tasks.

---

## End-to-End Closure Flow

```text
Human (IDE) -> Coordinator
  |
  +- OpenSpec: proposal + tasks + spec delta
  |    +- spec role
  |    +- design role (when the relevant scope requires it)
  |
  +- Local control plane + task worktree
  |    +- build role
  |    +- verify role
  |    +- guard role (when the relevant scope requires it)
  |    +- run role (when the relevant scope requires it)
  |    +- knowledge role
  |
  +- GitLab submit projection (only when the relevant scope requires it)
  |    +- ship role
  |
  +- Coordinator
       +- OpenSpec verify
       +- OpenSpec archive
       +- local task closure
       +- report back to Human
```

---

## Data Layout (Gitignored)

- `var/system/chronicle.jsonl`: durable append-only control-plane event stream; this is the
  cross-agent bus for replay, unread detection, and new-session recovery
- `var/tools/control_plane/board.md`: generated local view
- `var/tools/control_plane/directive.json`: runtime projection of the tracked active directive
- `var/tools/control_plane/leases/<task_id>.lock`: local lease files
- `var/tools/control_plane/presence/<agent_id>.json`: heartbeat plus optional metadata
- `var/tools/control_plane/.lock`: global local lock
- `var/tools/control_plane/git.lock`: git automation lock

Task `files` are repo-relative and use forward slashes for cross-platform overlap checks.

---

## Agent Identity

- Use unique `AGENT_ID` values across tools/providers.
- Keep the id stable for a session so leases and logs stay traceable.
- Recommended pattern: `<provider>-<session>`.

---

## Shared Storage

- Use a shared filesystem and set `CONTROL_PLANE_RUNTIME_DIR` to the same absolute path on all
  machines when coordination spans machines.
- Shared storage is a runtime coordination aid, not normative SSOT.

---

## Event Stream Contract

- The control-plane event bus is the durable Chronicle stream at `var/system/chronicle.jsonl`, not a
  live in-process message bus. Every agentic IDE, CLI, MCP server, and restarted chat session must
  be able to reconstruct coordination state from this stream plus presence and lease files.
- The stream descriptor is built from the shared
  `di_effect_core.events.stream.descriptor.EventStreamDescriptor` contract, so hosts see one machine
  shape for durable buses instead of tool-specific field conventions.
- Live hooks can observe event appends for local extension or telemetry, but they are never
  coordination authority. If a live subscriber misses a hook, `di-effect control-plane sync-state`
  must still recover from the durable stream.
- Agents consume the stream through `di-effect control-plane sync-state` or MCP
  `control_plane_sync_state`. The returned `event_stream` declares `role=event-bus` and
  `delivery=poll-cursor`; its token and cursor are the cache boundary. Stale tokens require
  replacing local memory with the returned `sync_state`.
- Agents acknowledge the stream only through `di-effect control-plane observe` or MCP
  `control_plane_observe`. Read-only status, doctor, board, and focus views must not advance
  `observed_event_id`.

---

## Awareness Loop

Awareness is the read/write contract for cross-agent convergence. It records active execution,
unresolved coordination scope, observation debt, ownership, and escalation in machine state instead
of chat memory.

### Awareness Inputs

- Worker heartbeats project both execution scope and coordination scope.
- Execution fields (`active_task_ids`, `active_subject_ids`, `active_context_refs`) describe work
  the agent is actively executing now.
- Coordination fields (`coordination_task_ids`, `coordination_subject_ids`,
  `coordination_context_refs`) describe unresolved collaboration scope that remains after release,
  handoff, notes, or other context-setting actions.
- Do not inflate active fields to keep a task visible. Put retained collaboration scope in
  coordination fields.
- Retained subject/context scope is valid only when it overlaps live peer heartbeat presence.
  Responsible-agent metadata without current peer presence is not a coordination edge.
- Handoff sync targets derive from peer task scope. If another agent still carries the same task in
  active or coordination scope while that task is handoff-ready or released for continuation, emit a
  `handoff` sync target for that peer.

### Fact and Action Layers

- Deduplicated `sync_edges` are the coordination fact layer.
- Derived `coordination_actions` are the action layer.
- `status`, `doctor`, `focus`, mutation reports, and `board.md` consume those shared layers
  directly; they do not rebuild private peer-state interpretations.
- When one `sync_edge` has unread debt for multiple peers, split it into one `coordination_action`
  per pending peer. Claim, acknowledgement, escalation, and focus routing are action-layer concerns.
- Coordination summaries count underlying facts, not duplicated viewpoints. `pending_handoffs`,
  `pending_conflicts`, and `sync_targets` collapse duplicate visibility of the same task/pair edge
  into one summary fact; observation-gap counts stay peer-specific because unread state is
  directional.

### Observation and Lifecycle

- Observation gaps are directional debt. The pending peer recorded in
  `pending_observation_agent_ids` owns the unread side of the edge.
- Classify gaps as `pending` for normal unread debt, `handoff-pending` when unread debt blocks
  handoff, and `stalled` when the unread peer is stale. Stale unread peers are blocking coordination
  debt.
- Acknowledgement uses `di-effect control-plane coord-ack`; it marks selected current actions as
  acknowledged and emits one durable coordination event.
- Ownership uses `di-effect control-plane coord-claim`; it marks selected actionable actions as
  claimed and emits one durable coordination event.
- Derived actions persist stable identity, first-seen/last-seen timestamps, recurrence cycle,
  acknowledgement metadata, claim metadata, escalation metadata, and final resolution.
  Rendering-only action state is not sufficient.
- Explicit acknowledgements, explicit claims, first escalation, and final resolution enter the
  shared event stream.

### Reclaimability

- A claim is authoritative only while it has live heartbeat support and fresh owner-authored
  progress on the implicated scope.
- Claims backed by stale or missing heartbeat state are reclaimable coordination debt.
- Claims that age without fresh owner-authored scoped progress become reclaimable `stuck-owner`
  debt.
- `stuck-owner` age is measured from the latest owner-authored scoped activity, not only from the
  original claim timestamp.
- Scope identity survives outside task ids. Event-only or scope-only debt retains the backing
  subject/context scope so unrelated context-only debts do not collapse into one shared owner.
- Blocking escalation and claim-progress reclaim windows come from the active directive, not hidden
  constants.
- `coord-claim` and automatic lease-side claim paths do not overwrite another live peer's
  non-reclaimable claim. Takeover requires explicit force; reclaimable claims can be adopted without
  force.

### Read and Mutation Surfaces

- Read-only surfaces (`status`, `doctor`, `focus`) do not mutate heartbeat acknowledgements or
  coordination runtime state.
- Observation refresh reads the current agent's persisted heartbeat as the primary source for
  retained coordination scope. Derived awareness views are fallback only when raw heartbeat state is
  unavailable.
- Projected read models preserve explicit active heartbeat scope when deleting it would collapse
  real sync edges because a lease is temporarily absent.
- High-frequency mutation commands (`lease-acquire`, `lease-release`, `note`) render the resulting
  coordination context immediately after mutation from the projected current heartbeat, not from
  stale pre-command awareness or cached blobs.

### Human-Facing Output

Human-facing coordination surfaces expose:

- unread coordination updates;
- prioritized coordination actions (`blocking`, `action`, `notice`) derived from shared facts;
- handoff-ready tasks;
- active conflict/overlap tasks;
- sync targets and their synchronization reasons;
- each sync target's current active or coordination task state;
- recent cross-agent coordination events.

When `--agent` is provided, `doctor` and `focus` render that agent's coordination view directly.

`focus`, `lease-acquire`, and background watch/autopilot loops all use the same
coordination-prioritized task selection rule: actionable observation gaps (`pending`,
`handoff-pending`, or `stalled`) outrank unrelated higher-score work. `lease-acquire` does not open
unrelated leases while blocking coordination debt exists unless `--force` is explicit. Acquiring a
task implicated by the coordination action is valid convergence work and claims the actionable
coordination debt.
