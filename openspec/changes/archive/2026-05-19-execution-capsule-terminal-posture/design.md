# Design: Execution Capsule Terminal Posture

---

## Context

After current-LTS extraction corpus absorption, `extraction corpus-slices` reports zero actionable
slices and only `deferred_post_lts` entries. The execution capsule already carries those raw facts
but its fallback `next_action` remains a generic inspection prompt. That fallback is useful when the
capsule lacks a recognized state, but it is noisy after the current-LTS queue is closed.

---

## Decisions

- Treat `current_lts_actionable_count == 0` plus disposition counts containing only
  `deferred_post_lts` as a current-LTS terminal posture.
- Add `extraction corpus.current_lts_terminal`, `extraction corpus.deferred_post_lts_count`, and
  bounded disposition counts so callers can make the same decision without reading full reports.
- Select `next_action.kind=current-lts-terminal-posture` for that state.
- Set `autocontinue_allowed=false` because there is no current-LTS implementation slice to open.
- Set `requires_human=false` because the terminal posture is not a human judgment gate; it is a
  machine-readable stop condition.

---

## Retrospective Notes

- A terminal machine state is better than a prose handoff. It prevents the next agent from burning
  context rediscovering that all current-LTS work is closed.
- Deferred post-LTS material remains visible and counted, but it is not promoted into current-LTS
  work by the capsule.
- The archived extraction evidence worktree remains a preserved extraction corpus. This change only
  changes the projection over that extraction corpus.
