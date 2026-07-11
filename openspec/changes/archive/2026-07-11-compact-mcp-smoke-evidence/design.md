# Design: Compact MCP Smoke Evidence

---

## Context

The smoke command uses full in-memory results for terminal diagnostics, then appends the same
results to `var/tools/mcp/events.jsonl`. Service-evidence checks read only a bounded byte tail from
that log. Persisting delegated tool payloads couples evidence availability to arbitrary response
size.

---

## Goals / Non-Goals

**Goals:**

- Keep persisted smoke evidence bounded while retaining server identity, status, error-log location,
  concise error text, and invoked tool names.
- Keep enough byte budget for a useful recent compact evidence window.
- Prove both invariants with RED/GREEN regression tests.

**Non-Goals:**

- Do not truncate the in-memory result used by the terminal summary.
- Do not redesign JSONL storage or service-evidence matching.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - OpenSpec 1.6 change creation, validation, and archive lifecycle.

- Repo-local extensions retained:

  - MCP smoke-event persistence and service-evidence tail policy remain repository-owned proof
    behavior.

- Rejected parallel workflow:

  - No second evidence store or alternate smoke command is introduced; the existing MCP bridge
    capability owns the invariant.

---

## Decisions

- Persist an allowlisted result projection containing `name`, `ok`, `errlog`, `error`, and `tools`.
  These fields prove service status and retain actionable diagnostics without raw delegated output.
- Raise the default tail budget from 200 KB to 8 MB. Compaction is the primary bound; the larger
  reader window protects evidence continuity during normal event bursts.
- Keep full results in memory until terminal summary emission completes, so operator diagnostics do
  not regress.

---

## Risks / Trade-offs

- Raw result payloads are no longer available in the durable smoke row: retain concise error and
  errlog references, and keep terminal summaries unchanged.
- A larger tail read may consume more memory: cap it at 8 MB and continue enforcing both byte and
  row limits.

---

## Migration Plan

- Apply the compact projection only to newly appended rows; retain backward-compatible reads of old
  rows.
- Validate focused tests, MCP proof gates, changed-scope policy, and closeout audit before landing.

---

## Open Questions

- None.
