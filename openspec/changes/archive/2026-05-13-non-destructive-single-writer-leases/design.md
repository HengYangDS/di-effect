# Design: Non-Destructive Single-Writer Leases

---

## Context

The previous single-writer guard improved diagnostics by distinguishing current, other-active, and
stale local agent sessions. Its remaining flaw is that the guard still uses process presence as the
blocking condition. That conflates three different facts:

- a process exists;
- a process is an agent/chat surface;
- a process owns mutation authority for this checkout in the active session.

Only the third fact should block writes.

---

## Goals / Non-Goals

**Goals:**

- Move blocking single-writer authority from process presence to active writer leases.
- Keep same-checkout process discovery visible as diagnostics for operator awareness.
- Ensure stale leases do not block default checks, while takeover remains explicit.
- Preserve read-only checks: no process termination and no lease deletion during validation.

**Non-Goals:**

- Do not implement network/distributed locks.
- Do not infer write ownership from editor windows, chat sessions, or terminal presence.
- Do not remove task lease acquisition/release workflows.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change <slug>`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local surfaces changed:

  - `di-effect repo check worktree single-writer`
  - local control-plane checkout writer guardrails
  - DEC/runbook collaboration guidance

- Rejected workflow:

  - Automatically terminating or deleting another local process. The only allowed takeover is a
    lease-state takeover after TTL expiry and explicit operator intent.

---

## Decisions

- Process-table discovery remains available as `ActiveAgentSession` diagnostics.
- Active writer leases are discovered from the control-plane runtime `leases/*.lock` records.
- A lease blocks a different writer only when it is non-stale and bound to the same checkout root.
- The policy check fails when more than one non-stale writer lease shares a checkout root; a single
  active writer lease is valid single-writer state.
- Stale leases are reported but do not fail the read-only single-writer validation.

---

## Risks / Trade-offs

- If a mutating path bypasses task leases entirely, process-table blocking no longer catches it.
  This is addressed by keeping mutating control-plane paths behind lease/coordination guardrails and
  by policy coverage.
- Lease TTL is a local heuristic. The safer failure mode is non-destructive: stale lease takeover is
  explicit and never terminates a process.

---

## Migration Plan

- Add lease discovery and writer-conflict helpers to the shared session runtime.
- Switch the CLI worktree single-writer check to lease conflicts plus process diagnostics.
- Route checkout guardrails through the new lease-aware helper.
- Update tests, DEC guidance, and runbook text.
- Archive after validation.

---

## Open Questions

- None.
