# Agentic Capability Boundary

---

## Role

`agentic` owns dynamic coordination and runtime orchestration for human-plus-agent workflows:
provider coordination, MCP bridge contracts, and runtime readiness or scheduling behavior.

---

## Owns

- control-plane master and provider coordination;
- MCP bridge contract behavior for agent-facing tools;
- Docker-first runtime expectations for agent tooling;
- Temporal runtime readiness and schedule-maintenance semantics.

---

## Excludes

- OpenSpec workflow governance (`governance`);
- validator semantics and proof policy (`quality`);
- static layer rules (`architecture`).

---

## Candidate Sub-capabilities

- `control-plane-coordination`
- `bridge-contracts`
- `runtime-health`

---

## Split Triggers

Promote a candidate when coordination, bridge, or runtime-health rules need independent
requirements and proofs rather than moving together as one agentic operating model.

---

## Merge Triggers

Keep candidates inside `agentic` while the same runtime and coordination owners still
change them as one operating surface.
