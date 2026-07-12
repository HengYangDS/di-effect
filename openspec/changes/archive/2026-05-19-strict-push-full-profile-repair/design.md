# Design: strict-push-full-profile-repair

## Gate Placement

Promotion-readiness already runs read-only command gates before task closeout and publication. The
strict quality audit belongs in that same graph because protected branch pre-push runs it before
remote mutation. Adding it there keeps the authority in the existing strict audit command and avoids
creating a second lint or Markdown policy implementation.

## Repair Scope

This change repairs only full-profile failures observed during the 2026-05-19 strict push attempt:
Ruff UP032 f-string diagnostics, strict-quality generated inventory freshness, and archived OpenSpec
Markdown/prose findings. It does not weaken strict audit policy or change the archived extraction
evidence worktree posture.
