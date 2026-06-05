# Change: Harness Review Trigger Feedback Loop Binding

---

## Why

Before this change, review triggers said when agents must revisit harness posture, but the row did
not state which executable feedback loop turns that trigger into proof. That left TDD as a separate
posture row instead of a binding on every trigger that can cause harness behavior changes.

## What Changes

- Require every review trigger to carry non-empty `feedback_loop_refs`.
- Validate each review trigger feedback-loop ref against declared `feedback_loops` rows.
- Project review trigger feedback-loop refs through JSON and human-readable status reports.
- Bind the real review triggers to the existing `test-first-feedback-loop`.

## Non-Goals

- Do not create a second lifecycle authority beside Tao or OpenSpec.
- Do not invent additional feedback loops before a distinct executable signal exists.
- Do not mutate runtime state, worktrees, or external providers.
