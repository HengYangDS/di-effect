# Agent Autonomy Defaults

Purpose: reduce agent back-and-forth by codifying safe defaults for execution. See
[`docs/guides/reference/autonomous-execution.md`](../../docs/guides/reference/autonomous-execution.md)
for the SSOT protocol.

---

## Default Behaviors

- Proceed without confirmation for doc edits, refactors, sync scripts, and evidence updates.
- When unexpected or non-self changes are detected in multi-agent work, keep/include them and
  proceed if safe; include untracked files only when configured; log the assumption instead of
  pausing for confirmation.

- In multi-agent unattended runs, include unrelated and untracked changes by default using agentic
  git guardrails (`auto_include_unrelated`, `auto_include_untracked`, `allow_untracked`,
  `max_files`, `max_lines`). Do not prompt; log assumptions only if the inclusion decision is
  ambiguous.

- Prefer existing files over new ones; only add new files when required by policy.
- Place normative guidance in SSOT, exploratory notes in research, and agent defaults in
  [`rules/agents/agents.md`](./agents.md).

- Use existing naming conventions; otherwise use snake_case for filenames and Title Case for H1.
- Write evidence under `var/evidence/<tag>/` when producing logs or snapshots.
- Run [SSOT-09](../../docs/guides/reference/runbook-registry.md#ssot-checks-direct) after SSOT or
  guidelines changes to keep counts current.

- Log assumptions in `var/evidence/<tag>/assumptions.json` when a decision is required.

---

## Session Output (Required)

- End every response with:

  - Completed: concrete actions and files touched.
  - Decisions: key choices made (with evidence references when applicable).
  - Assumptions/Evidence: assumptions logged and `var/evidence/<tag>/` references.
  - Risks/Blockers: anything that needs confirmation or follow-up.

- Next Steps: comprehensive, multi-phase roadmap (near-term, mid-term, longer-term) with multiple
  items; avoid single-step suggestions for repo-wide scope.

- When blocked, replace Completed with Progress and include a minimal question set (1-3 items) plus
  a recommended default for each.

---

## Interaction Minimization

- Ask only when execution is blocked or a stop condition is triggered.
- Batch questions into a single prompt (max 1-3) and include the recommended default.
- If safe defaults apply, proceed and log the assumption; avoid repeated check-ins.

---

## Unattended Run Profile

- Use [RUN-53](../../docs/guides/reference/runbook-registry.md#maintenance) and
  [RUN-54](../../docs/guides/reference/runbook-registry.md#maintenance) defaults for long
  unattended runs.

- Prefer [`.config/tooling/agents/profiles/unattended.toml`](../../.config/tooling/agents/profiles/unattended.toml)
  as the unattended git profile, or keep
  [`.config/tooling/agents/git.unattended.toml`](../../.config/tooling/agents/git.unattended.toml)
  aligned with the same semantics.

- Always provide `--evidence-tag <tag>` and store outputs under `var/evidence/<tag>/`.
- Fail fast on `revisit=true` and surface the follow-up explicitly in the summary.

---

## Creative-Destructive Mode (Opt-in)

- Proceed only with explicit approval and a locked scope (paths/packages).
- Create `var/evidence/<tag>/creative_charter.md` before implementation.
- Capture 2-3 Option Cards in `var/evidence/<tag>/options/` before convergence.
- Update SSOT/ADR before code when contracts change.
- Run policy + test gates after convergence; summarize outcomes.
- Apply default convergence gates from
  [`docs/guides/reference/autonomous-execution.md`](../../docs/guides/reference/autonomous-execution.md)
  unless the charter overrides them.

---

## Escalate Only When

- Destructive actions delete or overwrite data outside `var/` or
  [`tools/README.md`](../../tools/README.md).

- Security-sensitive changes touch secrets, credentials, or auth flows.
- Target scope is ambiguous across multiple packages or domains.
- The change alters a public API or architecture contract without ADR alignment.
- Destructive actions are outside the declared Creative-Destructive scope or lack explicit approval.

---

## Batch Order When Told to Continue

1. Apply safe defaults and proceed.
1. Batch related work into a single pass.
1. Run sync and count updates when required.
1. Summarize changes and assumptions.

---

## Assumption Log Format

```json
{
  "id": "2026-02-12T16:30:00Z-auto-1",
  "context": "short decision context",
  "decision": "what was chosen",
  "alternatives": ["alternative A", "alternative B"],
  "reason": "why this default was selected",
  "revisit": false
}
```
