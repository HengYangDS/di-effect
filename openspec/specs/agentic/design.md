# Agentic Capability Boundary

---

## Role

`agentic` owns dynamic coordination and runtime orchestration for human-plus-agent workflows:
provider coordination, MCP bridge contracts, and runtime readiness or scheduling behavior.

---

## Primary Invariant

`agentic` answers questions about runtime orchestration: who coordinates work, how
provider adapters stay isolated, how MCP bridges behave at runtime, and when an agentic
system is ready to operate.

---

## Routing Question

Use `agentic` when the main rule is about control-plane coordination, provider boundaries,
MCP bridge behavior, runtime readiness, or schedule-maintenance semantics.

---

## Sub-capability Registry

| Sub-capability               | Owns when...                                                                                                | Hand off when...                                                                                             | Historical Aliases |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | ------------------ |
| `control-plane-coordination` | the requirement governs master-provider rules, claims, or multi-agent coordination state                    | the question is about source-of-truth workflow policy (`governance`)                                         | -                  |
| `provider-boundaries`        | the requirement constrains provider adapter contracts or leakage across the control-plane port              | the question is about static dependency structure (`architecture`)                                           | -                  |
| `mcp-bridge-contracts`       | the requirement governs thin bridge behavior, CLI delegation, or agent-facing tool execution                | the question is about official OpenSpec surface ownership rather than runtime bridge behavior (`governance`) | `workflow-skills`  |
| `runtime-readiness`          | the requirement defines runtime doctor behavior, Docker-first assumptions, or readiness thresholds          | the question is about proof thresholds or CI evidence (`quality`)                                            | -                  |
| `schedule-maintenance`       | the requirement governs Temporal schedule semantics, catchup behavior, or maintenance operations at runtime | the question is about static loading patterns rather than runtime semantics (`architecture`)                 | -                  |

---

## Excludes

- OpenSpec workflow governance and official surface ownership (`governance`);
- validator semantics and evidence policy (`quality`);
- static layer and package rules (`architecture`).

---

## Promotion Guidance

Promote an agentic sub-capability only when coordination, bridge, or runtime-readiness
behavior acquires its own invariant, proof lane, and owner cadence. Runtime concerns that
still operate as one orchestration surface stay inside `agentic`.

---

## Merge Guidance

Keep or merge a concern inside `agentic` while the same runtime and coordination owners
still change it together and a split would mostly restate deployment topology.
