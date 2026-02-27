# Scope and Boundary

- **Primary Audience:** Engineers (agents and humans)
- **Secondary Audience:** Project stakeholders (reference)

> **Design Philosophy:** "Transform complexity into simplicity through clear contracts, composable
> modules, and evolutionary design."
>
> **Usage Note:** Principle-first guidance; execution protocol lives in `rules/agents/AGENTS.md` and
> `rules/agents/AUTONOMY.md`, while operational scripts and registries live in SSOT references.

- **Purpose:** Principle-first guidance for agents and developers in this repo.
- **Focus:** Stable design heuristics, decision frameworks, and project contracts.
- **Placement:** Transient operational detail lives in SSOT or appendices.
- **Conflict rule:** SSOT is authoritative; these guidelines explain how to decide and apply.
- **Reading order:** principles -> quick reference -> decision matrix -> patterns ->
  standards/quality -> advanced -> QA -> appendices.
- **Appendices:** Project-specific tables live in appendices to keep the main flow general.
- **Belongs here:** stable principles, cross-cutting constraints, decision thresholds, and design
  contracts.
- **Belongs in SSOT/runbooks:** volatile commands, full registries, version pins, and
  environment-specific steps.
- **Change rule:** If a rule changes with tooling or ops, move it to SSOT and reference it here.
- **Execution contract:** See `rules/agents/AGENTS.md` and `rules/agents/AUTONOMY.md`; do not
  restate here.

---

## Rule Hierarchy (Conflicts)

- Correctness > Safety > Clarity > Consistency > Convenience.
- SSOT > guidelines > local conventions > personal preference.
- Public API stability > internal refactor speed.
- Explicit contracts > implicit behavior; document exceptions in the change summary.

---

## Rules System

- Entry point: `rules/README.md`.
- Agent execution: `rules/agents/AGENTS.md` (entrypoint), `rules/agents/AUTONOMY.md`, and
  `rules/agents/COORDINATION.md`.
- Lint policy: `rules/lint/README.md`.
- Canonical operations: `docs/ssot/` (runbooks and enforcement).
