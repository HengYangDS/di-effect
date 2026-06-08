# Design: OpenSpec SDD Agent Closeout Guide

---

## Placement

The guide belongs in `openspec/changes/README.md` because it is lifecycle guidance for active and
archived changes. It does not belong in a vendor wrapper root or generated artifact.

## Closeout Contract

The checklist keeps these boundaries explicit:

- tracked edits happen in linked `task/*` worktrees
- OpenSpec archive remains the lifecycle authority
- control-plane audit remains read-only evidence
- local closeout happens from the primary `dev` checkout
- unrelated dirty or retained worktrees are not cleanup targets
