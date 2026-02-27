# Rules Index

Purpose: Define the repo rule system, its authority model, and where each rule type lives.

## First Principles

- Authority: SSOT > rules > local conventions.
- Audience: agent execution rules live under `rules/agents/`, engineering guidance in
  `rules/guidelines.md`.
- Volatility: stable guidance here; volatile ops and commands belong in SSOT/runbooks.
- Enforcement: lint schemas and baselines live under `rules/lint/`.

---

## Layout Map

| Path                  | Purpose                                                        |
| --------------------- | -------------------------------------------------------------- |
| `rules/agents/`       | Agent execution protocols and coordination.                    |
| `rules/guidelines.md` | Engineering principles and decision frameworks.                |
| `rules/lint/`         | Lint baselines, schema rules, and Vale styles.                 |
| `docs/ssot/`          | Canonical, enforceable policy and runbooks (higher authority). |

---

## Usage Order

1. Agents: start at `rules/agents/AGENTS.md` and follow its reference order.
2. Humans: start at `rules/guidelines.md` and follow SSOT links for operational detail.

---

## Change Discipline

- Do not add new top-level directories without SSOT approval.
- When a rule becomes tool- or environment-specific, move it into SSOT and link from rules.
- Keep rules MECE; avoid duplicating SSOT content or ADRs.

---

## Coordination

- Multi-agent coordination uses ACP-2 in `rules/agents/COORDINATION.md`.
- Coordination state lives under `var/tools/agents/` (event log + generated board).
