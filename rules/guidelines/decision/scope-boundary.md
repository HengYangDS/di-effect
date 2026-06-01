# Scope and Boundary

Purpose: decide where a rule fact belongs before editing. This prevents rules from becoming a
parallel SSOT.

---

## Contract

| Field     | Resolution                                                                                                                         |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Rules System](../../README.md), [Development Guidelines](../../guidelines.md), and [Tao source text](../../../system/tao.md).     |
| Trigger   | A rule, fact, threshold, command, config, or exception is added, moved, or disputed.                                               |
| Action    | Classify the fact by owner before editing; place volatile or machine facts in their SSOT/config owner and keep rules as interface. |
| Evidence  | Linked owner file, updated machine policy for changed machine facts, guideline link check, and the gate named by the owner.        |
| Stop      | Unknown owner, duplicate policy fact, prose-only exception, or lower-authority text conflicting with Tao/SSOT/config.              |

---

## Rule Hierarchy

1. Correctness
1. Safety
1. Clarity
1. Consistency
1. Convenience

Authority order is [Rules System](../../README.md#authority-order). If a lower authority conflicts
with a higher authority, obey the higher authority and fix the lower projection.

---

## Placement Test

| Fact Type                                                      | Home                                                                                                   |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Tao constitution, kernel interpretation, judgment, compression | [Tao source text](../../../system/tao.md)                                                              |
| Architecture, public API, package topology, durable policy     | [Docs Index](../../../docs/README.md) or ADR/DEC                                                       |
| Machine-enforced paths, budgets, registries, manifests         | [Repo policy](../../../.config/tooling/repo/) or `docs/_meta/`                                         |
| Governed change lifecycle and spec deltas                      | [OpenSpec change workflow](../../../openspec/changes/README.md)                                        |
| Agent loading, worktree, autonomy, coordination, directives    | [Agent Guide](../../agents/agents.md)                                                                  |
| Skill activation and MCP bridge contracts                      | [Skills](../../../skills/README.md) or [MCP runtime and bridge guidance](../../../tools/mcp/README.md) |
| Stable engineering decision rules and thresholds               | [Guidelines Index](../)                                                                                |
| Lint schemas and Vale styles                                   | [Lint Policy Rules](../../lint/README.md)                                                              |
| Commands and runtime procedures                                | [runbook registry](../../../docs/guides/reference/runbook-registry.md)                                 |

If a fact changes with environment, tool version, provider, or command implementation, keep it out
of guidelines and link to the owning runbook/config instead.

---

## Rule Admission

Admit a guideline only when it has:

- a durable trigger;
- one required action;
- a named authority;
- a named validation command or artifact;
- a stop condition.

Otherwise move it to documentation, convert it into a machine check, or delete it.

---

## Conflict Handling

- Explicit contracts beat implicit style.
- Schema/TOML/JSON gates beat prose summaries.
- Public API stability beats internal refactor convenience.
- Exceptions must be represented in governed policy data; prose-only exceptions do not authorize
  drift.
