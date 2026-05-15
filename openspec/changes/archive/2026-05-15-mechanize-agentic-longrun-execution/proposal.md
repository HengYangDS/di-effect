# Proposal: mechanize-agentic-longrun-execution

---

## Why

The repository already has transition workcells, controlled transition runs, and a single-agent
autonomy cycle report. The missing layer is a bounded long-run execution contract that lets an
agent continue through multiple phases without depending on chat history as the coordination store.

Current pain points:

- Long chats become the implicit plan, progress tracker, and resume state.
- Phase completion is narrated back to the user instead of persisted as compact machine-readable
  evidence.
- Follow-up planning is manual even when the next bounded phase is obvious.
- Humans and future agents need a low-token artifact that says what is done, what is next, what can
  run without asking, and what evidence closes the current batch.

---

## What Changes

In scope:

- Add a first-class long-run autonomy checkpoint payload with schema identity, phase rows, completed
  phase count, active phase, next action, evidence refs, and resume command.
- Add `di-effect repo autonomy longrun` as a concrete command-plane surface that materializes the
  checkpoint, appends a compact event row, and emits summary or JSON.
- Keep long-run state under the canonical autonomy artifact root.
- Add tests for payload construction, CLI output, artifact writes, and command-plane registry
  lookup.
- Document the human and agent usage pattern for long-running PyCharm/AI Chat sessions.

Out of scope:

- Executing arbitrary subprocess plans or hidden background loops.
- Mutating repository files outside the explicit implementation work done by the acting agent.
- Replacing transition profiles, transition workcells, task worktrees, OpenSpec, or Chronicle.
- Claiming multi-provider scheduling, Temporal orchestration, provider persistence, mutation,
  rollback, block mode, or auto mode support.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agentic-longrun-execution; reuse=extend; change=Agentic
  surfaces must persist bounded long-run execution checkpoints that allow phase completion,
  automatic next-phase planning, and resume without using chat transcript length as the state store;
  facet:lifecycle=runtime,validation; facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.autonomy.*`
  - command-plane registry catalog extension for autonomy runtime
  - autonomy and command-plane unit tests
  - `docs/operations/agentic-workspace.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Adds a new command and artifact files only.
  - Existing autonomy cycle and transition commands remain compatible.
  - The command writes bounded local artifacts and does not start processes or execute role work.
