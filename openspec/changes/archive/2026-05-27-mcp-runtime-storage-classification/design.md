# Design: Narrow MCP Runtime Storage Classification

---

## Context

The storage audit is part of the skill evolution loop. Its purpose is not to bless every runtime
JSONL file, but to distinguish append-only streams with bounded consumers from unclassified streams
that need an owner decision.

There are two MCP-related JSONL families:

- `var/tools/mcp/events.jsonl` and `var/tools/mcp/**/mcp_servers/events.jsonl` carry service or
  smoke evidence used by MCP gates and storage posture checks.
- `var/tools/control_plane/mcp_servers/events.jsonl` carries MCP server runtime heartbeat and drift
  state under the control-plane runtime directory.

Only the first family has a declared service-evidence reader. Treating the second family as service
evidence conflates two subjects and can suppress legitimate projection work when the control-plane
runtime log grows.

---

## Decision

Remove the explicit control-plane MCP server runtime path from the known bounded stream strategy
map. Keep the generic nested MCP smoke rule limited to `var/tools/mcp/**/mcp_servers/events.jsonl`.

With this change:

- small control-plane server runtime logs remain small append-only evidence;
- large control-plane server runtime logs become projection candidates until a bounded reader,
  compaction rule, or projection is declared;
- MCP service evidence keeps its existing bounded posture.

This follows Tao's subject boundary: service evidence and server runtime state are related, but they
are not the same governed stream.

---

## Alternatives

- **Add a reader for control-plane server runtime events now**: deferred. There is not enough
  evidence of a stable query need beyond storage classification. Adding a reader would create a new
  mechanism before the subject demands it.
- **Move the control-plane runtime log under `var/tools/mcp/`**: rejected. The path reflects the
  control-plane runtime owner; relocating it would confuse storage coordinates with semantic
  classification.
- **Keep the broad whitelist**: rejected. It hides the exact class of false negative the storage
  audit is meant to surface.
