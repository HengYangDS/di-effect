# Mcp Bridge Contracts Delta

---

## ADDED Requirements

### Requirement: MCP Smoke Evidence Stays Bounded And Diagnosable

Repository MCP smoke evidence MUST keep durable event rows bounded without discarding the fields
required to prove service status or diagnose failures.

#### Scenario: persisted smoke result omits delegated output

- GIVEN an MCP smoke result contains a large delegated tool `result`
- WHEN `di-effect workspace mcp smoke` appends its durable `mcp_smoke` event
- THEN the persisted result MUST omit the raw delegated `result`
- AND it MUST retain present values for `name`, `ok`, `errlog`, `error`, and `tools`
- AND human-facing smoke summaries MUST remain able to use the full in-memory result

#### Scenario: service evidence reads a practical recent tail

- GIVEN service evidence loads the default tail of `var/tools/mcp/events.jsonl`
- WHEN no explicit byte budget is supplied
- THEN the reader MUST cap the tail at 8 MB
- AND it MUST continue applying the configured row limit and invalid-row handling
