## MODIFIED Requirements

### Requirement: MCP Smoke Event Streams Stay Bounded

Skill opportunity evidence storage audit MUST classify MCP smoke event streams as known bounded MCP
service evidence streams instead of waiting for size growth to create unclassified projection
candidates.

#### Scenario: control-plane MCP server runtime events are not service evidence

- GIVEN a JSONL stream exists at `var/tools/control_plane/mcp_servers/events.jsonl`
- AND the stream grows beyond the generic small-file scan threshold
- WHEN `di-effect repo opportunity skill-scan` audits evidence storage posture
- THEN the audit MUST NOT classify that stream as bounded MCP service evidence solely because it is
  an MCP server runtime log
- AND the audit MUST route it as an unclassified projection candidate until a bounded reader,
  compaction rule, or projection is declared for that stream
- AND the emitted opportunity MUST keep the existing `di-effect-skill-portfolio-governance` owner
  rather than creating a new MCP runtime skill
