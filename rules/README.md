# Rules System

Purpose: define the repo rules surface, authority, placement, and entrypoints.

---

## First Principles

- Rules guide behavior; SSOT governs policy and operations.
- Separate normative policy (SSOT) from guidance (rules).
- Keep rules MECE and link-driven; avoid duplicating SSOT or ADR content.
- Repo root stays clean; new top-level directories require SSOT approval.

---

## Authority Order

1. SSOT: [Docs Index](../docs/README.md)
1. ADRs: [ADR Index](../docs/adr/adr-index.md)
1. Rules: [rules/README.md](README.md)
1. Local conventions: package or team docs

If conflicts exist, obey the highest authority.

---

## Placement Taxonomy

- Agent execution protocol: [rules/agents/](./agents/agents.md)
- Engineering guidance: [rules/guidelines.md](./guidelines.md) (content under
  [rules/guidelines/](./guidelines/))

- Lint baselines and schemas: [rules/lint/](./lint/README.md)
- Operational commands and registries: [Docs Index](../docs/README.md) and
  [Runbook Registry](../docs/guides/reference/runbook-registry.md)

The lowercase root activation filename is prohibited.
The neutral host activation entrypoint is [AGENTS.md](../AGENTS.md), and the
rules-based agent entrypoint lives in
[rules/agents/agents.md](./agents/agents.md).

---

## Entry Points

- Agents: start at [rules/agents/agents.md](./agents/agents.md).
- Hosts/tooling: start at [AGENTS.md](../AGENTS.md).
- Humans: start at [rules/guidelines.md](./guidelines.md).
- Lint/CI: start at [rules/lint/README.md](./lint/README.md).

---

## Coordination

- Control-plane coordination is the standard protocol; see
  [rules/agents/coordination.md](./agents/coordination.md).

- Coordination state is stored under `var/tools/agents/`.

---

## Change Discipline

- When a rule becomes tool- or environment-specific, move it into SSOT and
  link from rules.

- Update rules before changing automation or execution defaults.
- Keep links current; remove redundant statements when SSOT/ADR already covers
  the topic.
