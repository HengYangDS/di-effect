---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Adapter Template - Canonical

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Minimal adapter contract for extensions (operational checklist derived from the Integration
Architecture Pattern Set):

1. Define adapter module with a single public factory.
1. Accept DepKey or explicit TypeKey or NameKey.
1. Validate optional dependency at first use.
1. Validate metadata against the policy registry (SSOT) with the selected profile; strict in CI;
   runtime warns and preserves unknown keys; default profile is base; governance profile requires
   `audit.sink` and `ownership.team`. Keep Policy DSL - Metadata Keys aligned as the documentation
   mirror.
1. Normalize runtime context (run_id, task_id, schedule_time, attempt, upstream_tasks).
1. Derive deterministic event run keys from event.id plus optional partition for event-triggered
   exports.
1. Validate precedence and conflict rules; adapter defaults apply only when metadata is missing.

**Continued**: 8. Map operational failures to core exceptions. 9. Emit core hook payloads for
observability. 10. Preserve deterministic ordering and stable identifiers in exports. 11. Provide
parity tests for local execution vs adapter export.
