# Design: chronicle-bound-completion-claims

---

## Boundary

The change hardens an existing projection. It does not introduce a new claim type, a new task
lifecycle state, or a new Chronicle writer.

Completion claims remain derived by
`di_effect_cli.control_plane.state.analysis.task.completion_claims`. Status, convergence, and
awareness continue to call that projection instead of carrying separate rules.

---

## Evidence Model

The completion-claim context will load the shared Chronicle file when a repository root is
available:

```text
var/system/chronicle.jsonl
```

The implementation will match rows by bounded task identity:

- explicit `task_id`
- payload `task_id`
- explicit `task_branch`
- payload `task_branch`

The projected reference is compact and stable enough for agent-facing payloads:

```text
var/system/chronicle.jsonl#task=<task-id>
var/system/chronicle.jsonl#task_branch=<task-branch>
var/system/chronicle.jsonl#event_id=<event-id>
```

The projection reports only refs, not full Chronicle rows.

---

## Claim Semantics

`local_task_complete.ready` becomes true only when:

- the existing closeout plan is ready; and
- matching Chronicle evidence exists for the task identity.

`publication_complete.ready` remains stronger. It requires:

- local task completion;
- a clean workspace;
- task branch role and local ref proof;
- public ref containment;
- retained remote CI success evidence; and
- matching Chronicle evidence.

Both claim payloads include:

- `proof_refs`: existing proof command, Git, and CI proof refs;
- `chronicle_refs`: matching Chronicle refs;
- `evidence_refs`: non-command evidence refs, including Chronicle and CI evidence when present;
- `blocking_gaps`: missing evidence or proof gaps.

---

## Failure Posture

If the repo root is missing, not a Git checkout, or has no matching Chronicle evidence, the claim
must remain conservative. The missing Chronicle condition is reported as `chronicle_evidence` rather
than hidden behind generic `publication_proof`.

This is intentionally stricter than the prior projection. The point of the change is to stop
claiming completion readiness from closeout prose alone.

---

## Non-Goals

- Do not append Chronicle rows.
- Do not physically compact or normalize Chronicle files.
- Do not embed Chronicle row bodies in status, convergence, or awareness payloads.
- Do not make Chronicle the owner of OpenSpec or task-closeout lifecycle semantics.
