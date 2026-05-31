# Agent Autonomy Defaults

Purpose: reduce agent back-and-forth by codifying safe defaults for execution. See
[`docs/guides/reference/autonomous-execution.md`][authority-autonomous-execution] for the SSOT
protocol.

---

## Contract

| Field     | Resolution                                                                                                                                                      |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Autonomous execution][authority-autonomous-execution], [rules/agents/agents.md](../agents.md), [system/tao.md](../../../system/tao.md), and active directives. |
| Trigger   | The user asks to continue, the session has safe defaults, or an unattended/long-running agent cycle is executing.                                               |
| Action    | Proceed under safe defaults, batch related work, log assumptions, and escalate only on the defined stop conditions.                                             |
| Evidence  | `var/evidence/<tag>/assumptions.json`, gate output, runtime artifacts, and a closeout summary that names assumptions and blockers.                              |
| Stop      | Destructive action outside scope, security-sensitive authority changes, unresolved target ambiguity, missing ADR/SSOT, or bad proof.                            |

---

## Default Behaviors

- Proceed without confirmation for doc edits, refactors, sync commands, and evidence updates.
- When unexpected or non-self changes are detected in multi-agent work, keep/include them and
  proceed if safe; include untracked files only when configured; log the assumption instead of
  pausing for confirmation.
- When peer changes touch the same semantic surface, do not ask the Human to arbitrate compatible
  technical directions. Evaluate against Tao, SSOT, active directives, and gates; accept the
  higher-authority compatible direction, integrate without overwriting peer work, and record
  evidence.
- In multi-agent unattended runs, include unrelated and untracked changes by default using agentic
  git guardrails (`auto_include_unrelated`, `auto_include_untracked`, `allow_untracked`,
  `max_files`, `max_lines`). Do not prompt; log assumptions only if the inclusion decision is
  ambiguous.
- Edit existing owner files before adding files; add new files only when required by policy.
- Place normative guidance in SSOT, exploratory notes in research, and agent defaults in
  [`rules/agents/agents.md`](../agents.md).
- Use existing naming conventions; otherwise use snake_case for filenames and Title Case for H1.
- Write evidence under `var/evidence/<tag>/` when producing logs or snapshots.
- Run [SSOT-09](../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct) after SSOT or
  guidelines changes to keep counts current.
- Log assumptions in `var/evidence/<tag>/assumptions.json` when a decision is required.

---

## Session Output (Required)

- For completed work, close with:

  - Completed: concrete actions and files touched.
  - Decisions: key choices made (with evidence references when applicable).
  - Assumptions/Evidence: assumptions logged and `var/evidence/<tag>/` references.
  - Risks/Blockers: anything that still needs confirmation or follow-up; say when no residual
    blocker remains.

- Include Next Steps only when the user asks for planning guidance or when real residual work,
  blocked state, release observation, or operations follow-up remains. Keep those steps bounded to
  the remaining scope and proof path; do not manufacture a comprehensive roadmap after proven
  closeout.
- When blocked, replace Completed with Progress and include a minimal question set (1-3 items) plus
  a recommended default for each.

---

## Interaction Minimization

- Ask only when execution is blocked or a stop condition is triggered.
- Same-surface peer edits are not a stop condition by themselves; stop only when integration would
  delete or overwrite peer/user work outside scope, when directions remain mutually exclusive after
  authority evaluation, when evidence is insufficient, or when security-sensitive authority changes.
- Batch questions into a single prompt (max 1-3) and include the recommended default.
- If safe defaults apply, proceed and log the assumption; do not repeat the same confirmation
  request.

---

## Unattended Run Profile

- Use the current single-agent autonomy command surface for unattended cycles:

  ```bash
  di-effect repo autonomy single-agent \
    --profile daily \
    --stage full \
    --invocation-trigger scheduled \
    --invocation-reason auto_daily \
    --enable-opportunity-discovery \
    --verify-mode fast
  ```

- Run `di-effect repo governance report handoff-recovery --check` after the cycle.
- Use [`.config/tooling/control_plane/profiles/unattended.toml`][profile-unattended] as the
  unattended git profile when available; otherwise keep
  [`.config/tooling/control_plane/git.unattended.toml`][profile-unattended-git] aligned with the
  same semantics.
- Read `var/artifacts/autonomy/latest_cycle.json` and `var/artifacts/autonomy/events.jsonl` as the
  cycle evidence surfaces.
- Fail fast when cycle artifacts or handoff-recovery output report revisit/follow-up work, and
  surface the follow-up explicitly in the summary.

---

## Creative-Destructive Mode (Opt-in)

- Proceed only with explicit approval and a locked scope (paths/packages).
- Create `var/evidence/<tag>/creative_brief.md` before implementation.
- Capture 2-3 Option Cards in `var/evidence/<tag>/options/` before convergence.
- Update SSOT/ADR before code when contracts change.
- Run policy + test gates after convergence; summarize outcomes.
- Apply default convergence gates from
  [`docs/guides/reference/autonomous-execution.md`][authority-autonomous-execution] unless the brief
  overrides them.

---

## Escalate Only When

- Destructive actions delete or overwrite data outside `var/` or
  [`tools/README.md`](../../../tools/README.md).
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

## Long-Running Convergence Protocol

When the user asks to continue a repository-wide convergence effort, execute the active directive's
`runtime_projection.autonomous_convergence_protocol` without asking for the next step. Treat it as a
residual-driven fixpoint operator, not a fixed stage list: read the current proof residuals, choose
the largest repeatable protocol family or owner-budget violation with a real semantic owner, rewrite
same-family production/tests/docs into that owner, harden recurrence after eliminating a repeatable
family, run the proof again, and derive the next batch from the remaining residuals. Continue while
strict gates fail, a repeatable protocol family remains, an owner remains over budget, same-family
callsites remain outside the canonical owner, or tests duplicate lifecycle assertions. Ask only for
the directive stop conditions: unsafe overwrite outside owned scope, mutually exclusive directions
after SSOT/policy evaluation, insufficient evidence, or security-sensitive authority changes. The
protocol's canonical proof command is the directive-owned
`di-effect policy run --profile kernel-convergence-closure`; do not replace it with local wrappers.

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

[authority-autonomous-execution]: ../../../docs/guides/reference/autonomous-execution.md
[profile-unattended]: ../../../.config/tooling/control_plane/profiles/unattended.toml
[profile-unattended-git]: ../../../.config/tooling/control_plane/git.unattended.toml
