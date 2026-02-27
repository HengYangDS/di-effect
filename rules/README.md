# Rules System

Purpose: define the repo rules surface, authority, placement, and entrypoints.

## First Principles

- Rules guide behavior; SSOT governs policy and operations.
- Separate normative policy (SSOT) from guidance (rules).
- Keep rules MECE and link-driven; avoid duplicating SSOT or ADR content.
- Repo root stays clean; new top-level directories require SSOT approval.

---

## Authority Order

1. SSOT: `docs/ssot/`
2. ADRs: `docs/ssot/adr/`
3. Rules: `rules/`
4. Local conventions: package or team docs

If conflicts exist, obey the highest authority.

---

## Placement Taxonomy

- Agent execution protocol: `rules/agents/`
- Engineering guidance: `rules/guidelines.md`
- Lint baselines and schemas: `rules/lint/`
- Operational commands and registries: `docs/ssot/` (runbooks)

Root-level `AGENTS.md` is prohibited; the agent entrypoint lives in `rules/agents/AGENTS.md`.

---

## Entry Points

- Agents: start at `rules/agents/AGENTS.md`.
- Humans: start at `rules/guidelines.md`.
- Lint/CI: start at `rules/lint/README.md`.

---

## Coordination

- ACP-2 is the standard coordination protocol; see `rules/agents/COORDINATION.md`.
- Coordination state is stored under `var/tools/agents/`.

---

## Change Discipline

- When a rule becomes tool- or environment-specific, move it into SSOT and link from rules.
- Update rules before changing automation or execution defaults.
- Keep links current; remove redundant statements when SSOT/ADR already covers the topic.
