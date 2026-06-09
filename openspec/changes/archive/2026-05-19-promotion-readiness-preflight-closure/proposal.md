# Change: promotion-readiness-preflight-closure

## Why

Strict push still found late blockers after local focused proof: module-dependency violations,
strict Markdown format drift, and repeated task-worktree host-environment preparation. Those are
process defects, not incidental operator noise.

## What Changes

- Extend promotion-readiness run-check gates with changed-scope Markdown format and
  module-dependency contract checks.
- Allow linked task worktrees to reuse the primary checkout's import-ready pixi Python without
  preparing duplicate task-local host environments.
- Keep promotion-readiness read-only, fail-closed, and inside allowed process or command-plane
  observation boundaries.

## Non-Goals

- Publishing local `task/*` branches.
- Changing the current runtime line support boundary.
- Adding forwarding, alias, deprecated, or compatibility wrapper surfaces.
