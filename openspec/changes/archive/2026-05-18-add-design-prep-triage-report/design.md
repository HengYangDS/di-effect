# Design: Design-Prep Triage Report

## Context

The design-prep terminal account already says which entries are queued, closed, or deferred. It does
not explain what kind of work remains. That forces every agent to rescan hundreds of paths before
deciding whether to review configuration, docs, rules, skills, package code, or tests.

## Decisions

1. Add a new read-only report instead of changing the terminal account schema.
1. Classify entries by stable path semantics and disposition group.
1. Emit recommended actions as planning hints only.
1. Exclude closed entries by default, with an `--include-closed` option for audits.
1. Keep path previews bounded to protect context usage.

## Non-Goals

- No automatic resolution decisions.
- No content diff inspection.
- No mutation of the retained design-prep worktree or branch.

## Validation

- Unit tests cover semantic category grouping and closed generated projection visibility.
- CLI smoke validates `di-effect repo task-branch design-prep-triage`.
- OpenSpec validation and archive layout close the change.
