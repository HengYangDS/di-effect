# Active Agent Directives

Purpose: index the enforced repo-wide directives and define how agents load, project, and obey them.
Machine facts live in the linked JSON payloads; this file is the human-readable operating contract.

---

## Contract

| Field     | Resolution                                                                                                                                                                                    |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [command-plane directive JSON][directive-command-plane-json], [DEC-011][decision-command-plane-convergence], [rules/README.md](../../README.md), and [system/tao.md](../../../system/tao.md). |
| Trigger   | Task creation/update, lease acquisition, commit, handoff, closeout, projection, or any change touching directive-governed paths.                                                              |
| Action    | Load the tracked JSON payload, project it into runtime state, align task metadata, and fail closed when active work drifts from revision.                                                     |
| Evidence  | `di-effect repo check governance agent-directives`, `di-effect control-plane sync-state`, directive projection, and task metadata fields.                                                     |
| Stop      | Stale directive acknowledgement, stale sync-state, missing governed metadata, deleted-path resurrection, or noncanonical command guidance.                                                    |

---

## Loading Order

- Read this file after [rules/agents/agents.md](../agents.md).
- Load the active machine payload from
  [docs/\_meta/agent_directives/command_plane_convergence.json][directive-command-plane-json].
- Project the active revision into `var/tools/control_plane/directive.json`.
- Heartbeats, task metadata, changed-scope governance facts, and lease flows must reflect the active
  directive revision.

---

## Enforcement Contract

- The linked JSON payload is the machine authority for directive id, revision, governed paths,
  required task metadata, runtime projection fields, policy gates, deleted-path guards, and
  coordination timing.
- Before task creation, task update, lease acquisition, commit, handoff, closeout, or projection,
  runtime state must compare `var/tools/control_plane/directive.json` with the tracked payload and
  refresh stale local projections.
- Mutation paths fail closed when the selected agent has stale directive acknowledgement, stale
  sync-state, unread blocking coordination debt, or governed task metadata that does not satisfy the
  directive.
- Public command guidance must use the `di-effect` command plane. Noncanonical aliases, root-script
  examples, package-root forwarding facades, and wrapper-only compatibility surfaces are debt to
  remove, not interfaces to preserve.
- Closure for directive-governed work requires explicit gate evidence for the affected surface.
  Prose rationale without command evidence is not enough.

---

## Failure Triage

When `di-effect repo check governance agent-directives` fails, classify the first failing signal
before editing:

- Markdown projection mismatch: this file is missing the active directive heading, revision, link,
  or human summary alignment. Fix this file, then rerun the directive gate.
- JSON payload mismatch: the tracked directive payload is stale, incomplete, or points at the wrong
  governed paths. Fix the JSON authority and any required durable rationale before changing runtime
  projections.
- Missing semantic owner surface: a required owner module, boundary, scan root, or test surface is
  absent. Restore the canonical semantic owner rather than adding a wrapper, alias, or exception.
- Deleted-path or deleted-import resurrection: remove the recreated path, import, root-script
  surface, forwarding facade, or noncanonical alias that the directive declares retired.
- Runtime projection drift: refresh through `di-effect control-plane sync-state` and the directive
  projection path before retrying write flows.

Stop when the directive gate reports the active id/revision and affected owner surfaces cleanly, or
when the remaining failure is recorded as explicit structural debt with the exact missing owner and
next validation command.

---

## Active Directive

### `repo.command_plane_convergence` rev 28

- Authority:
  [docs/\_meta/agent_directives/command_plane_convergence.json][directive-command-plane-json]
- Durable rationale: [DEC-011][decision-command-plane-convergence]
- Summary: converge governed command surfaces on the `di-effect` root CLI; package-owned command
  modules are implementation, not public entrypoints.
- End state: one public command plane (`di-effect`), one command registry authority under
  `packages/di-effect-cli`, no noncanonical root script public surface, no forwarding aliases as
  compatibility shields.
- Governed work: tasks touching active repository guidance, command surfaces, package code, tool
  configuration, OpenSpec materials, skills, or tracked tool wrappers must contract toward the
  active JSON directive automatically.
- Required task metadata: governed tasks carry the directive-required compaction/reuse subject
  fields from the JSON payload before lease acquisition or closeout.
- Runtime gate: `di-effect control-plane sync-state` is the machine synchronization boundary; write
  paths treat `sync_state.refresh_required` and `sync_state.blocked` as fail-closed preflight
  inputs.
- Coordination timing: use the active JSON payload for blocking-debt escalation and reclaimable
  ownership windows; do not encode hidden constants in agent instructions.
- Autonomous convergence timing: use the active JSON payload's
  `runtime_projection.autonomous_convergence_protocol` as the long-running execution contract.
  Agents run the residual-driven fixpoint operator instead of a fixed stage list: read current proof
  residuals, choose the largest repeatable protocol family or owner-budget violation, collapse it
  into the highest semantic owner, harden recurrence, prove again, and derive the next batch from
  the new residuals. The canonical closure proof is the protocol's `proof_command`; for revision 28
  it is `di-effect policy run --profile kernel-convergence-closure`. Do not introduce local wrapper
  proof lanes.
- Collaboration arbitration: agents own the default technical decision. When peer work touches the
  same surface, evaluate it against Tao, SSOT, directives, and gates; absorb compatible directions
  without asking the Human to choose. Ask only when accepting would overwrite work outside scope,
  when directions remain mutually exclusive after authority evaluation, when evidence is
  insufficient to prove the higher-authority direction, or when secrets/security authority changes.

---

## Agent Meaning

- Use `di-effect ...` in new or rewritten command guidance.
- Do not recreate root `scripts/`, `scripts.*` imports, package-root forwarding APIs, deleted flat
  runtime shards, or noncanonical alias names as caller-preservation shields.
- Keep package and `.githooks` `__init__.py` files declaration-only unless a policy-approved
  package-level state field is required.
- Use public semantic leaves for cross-module contracts; do not promote `_private` names or alias
  shells into public orchestration.
- When directive-governed work repeats manual glue, extract it into the canonical semantic owner
  instead of adding another wrapper or exception budget.
- Do not pause merely because another agent changed the same semantic surface. Pause only for the
  JSON-defined arbitration stop conditions; otherwise integrate the accepted direction and record
  evidence.
- If the directive payload and this Markdown summary appear to disagree, obey the JSON payload and
  fix this summary.

[decision-command-plane-convergence]: ../../../docs/dec/accepted/dec-011-single-command-plane-and-directive-driven-convergence.md
[directive-command-plane-json]: ../../../docs/_meta/agent_directives/command_plane_convergence.json
