# Proposal: OpenSpec SDD Agent Closeout Guide

---

## Why

Agents need one local checklist for SDD/OpenSpec work that connects active changes, task worktrees,
control-plane audit evidence, archive, commit, and task-branch closeout. Without that sequence,
stale worktrees and half-archived OpenSpec changes become recurring operational residue.

## What Changes

- Add an agent SDD closeout loop to the OpenSpec change workflow guide.
- Include the control-plane audit as evidence before commit and closeout.
- State the local-only task branch closeout verification steps.
- State that unrelated dirty or retained worktrees must not be deleted as cleanup.

## Non-Goals

- No new CLI behavior.
- No remote publication workflow.
- No replacement for official OpenSpec archive semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-agent-closeout-guide; reuse=extend; change=repo-local
  OpenSpec workflow guidance records the SDD agent closeout loop and audit proof expectations;
  facet:lifecycle=authoring,validation; facet:surface=docs; facet:execution=host;
  facet:consumer=agent,human; facet:authority=repo-local

## Impact

- Affected docs:

  - `openspec/changes/README.md`

- Affected spec:

  - `openspec/specs/openspec-validation/spec.md`
