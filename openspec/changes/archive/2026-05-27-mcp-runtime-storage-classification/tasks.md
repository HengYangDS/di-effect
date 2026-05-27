# Tasks: Narrow MCP Runtime Storage Classification

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-05-27

---

## Implementation

- [x] 1.1 Remove the control-plane MCP server runtime path from the bounded MCP service-evidence
  whitelist.
- [x] 1.2 Add a focused storage-audit regression test for the control-plane runtime JSONL false
  negative.
- [x] 1.3 Update the skill evolution reference and live OpenSpec requirement.

## Verification

- [x] 2.1 Run focused storage-audit tests.
- [x] 2.2 Run `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- [x] 2.3 Run OpenSpec validate, archive-layout/live-spec-diff/spec-deltas, docs, and changed-scope
  policy gates.
