# Proposal: Change Lifecycle Spec Format Repair

---

## Why

The broad local policy pass reached a remaining Markdown formatter drift in the live
`change-lifecycle` specification. The live edit is formatting-only, but the file is an OpenSpec
capability surface and therefore needs explicit review evidence before closeout.

This change records the formatter repair without altering OpenSpec lifecycle semantics.

## What Changes

In scope:

- Normalize the affected paragraph in `openspec/specs/change-lifecycle/spec.md` through the
  repository Markdown formatter.
- Record the change against the existing `change-lifecycle` capability as a formatter-only repair.
- Archive the review evidence with `--skip-specs`, because the live spec is already synchronized in
  this task worktree.

Out of scope:

- No lifecycle rule, archive rule, task-branch rule, or validation behavior changes.
- No new OpenSpec workflow dialect or capability owner.
- No broad rewrite of neighboring change-lifecycle requirements or archived history.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=live-spec-change-lifecycle-format; reuse=extend; change=the live
  change-lifecycle spec closes repository Markdown formatter drift without semantic lifecycle
  changes; facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- `openspec/specs/change-lifecycle/spec.md`
- OpenSpec review evidence for the formatter-only live spec repair.
