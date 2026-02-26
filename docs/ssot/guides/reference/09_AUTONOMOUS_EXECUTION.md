# Autonomous Execution

- **Doc ID**: DOC-GUIDE-022
- **Status**: Active
- **Last Updated**: 2026-02-26
- **Owner**: Architecture Committee
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa ->
  Shu -> Yong)

**Back**: [README.md](README.md)

---

## 1. Purpose

> **Section Goal**: Define the autonomous execution protocol for agents and document how
> assumptions, evidence, and safety gates are handled.

Autonomous execution is the default operating mode for agents in this repo. It means continuing
without repeated confirmations while recording assumptions and keeping SSOT, evidence, and safety
gates consistent.

---

## 2. Scope and Non-Goals

> **Section Goal**: Set clear boundaries for what this protocol covers.

In scope:

- Agent execution behavior for safe changes.
- Assumption logging and evidence retention.
- Runbook mapping for autonomous workflows.

Out of scope:

- Scheduled automation or timers (use external schedulers if needed).
- Changes to public APIs without ADR updates.
- Security or destructive operations without explicit approval.

---

## 3. Definitions

> **Section Goal**: Clarify key terms and avoid ambiguity.

- Autonomous execution: continue without repeated confirmation, while logging assumptions and
  evidence.
- Assumption: a default decision made when multiple choices exist.
- Evidence: artifacts and logs stored under `var/evidence/<tag>`.
- Revisit flag: `revisit=true` marks items that require explicit follow-up.

---

## 4. Execution Protocol

> **Section Goal**: Provide the MECE rules for when to proceed or stop.

Proceed by default when all conditions are true:

- The change is non-destructive (docs, refactors, evidence updates).
- The target scope is unambiguous.
- The change stays within current SSOT/ADR guidance.
- Assumptions are logged when defaults are applied.

Stop and request confirmation when any condition is true:

- Destructive actions delete or overwrite data outside `var/` or `tools/`.
- Security-sensitive changes touch secrets, credentials, or auth flows.
- The change alters a public API or architecture contract without ADR alignment.
- Target scope is ambiguous across multiple packages or domains.

---

## 5. Assumptions and Defaults

> **Section Goal**: Standardize how defaults are recorded.

- Log assumptions in `var/evidence/<tag>/assumptions.json`.
- Use one entry per decision; do not overwrite existing entries.
- Treat `revisit=true` as a required follow-up item.

Schema:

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

---

## 6. Evidence and Artifacts

> **Section Goal**: Keep evidence placement consistent and DRY.

- Evidence lives under `var/evidence/<tag>/`.
- Summaries belong under `var/artifacts/assumptions/`.
- Do not store raw command logs inside SSOT docs.

---

## 7. Runbook Mapping

> **Section Goal**: Link the protocol to canonical commands.

- RUN-53 (autonomous evolution): `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- RUN-54 (assumption summary): `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`

Default flags:

- RUN-53: `--profile daily --evidence-tag auto_daily --fail-on-revisit`
- RUN-54: `--path var/evidence --output var/artifacts/assumptions/summary.txt --fail-on-revisit`

---

## 8. Session Closure

> **Section Goal**: Ensure autonomous runs conclude with a consistent, actionable summary.

- Every autonomous run ends with a concise summary that includes:
  - Completed work (files touched, runbooks invoked).
  - Key decisions (with evidence references).
  - Assumptions/evidence tag and location (`var/evidence/<tag>/`).
  - Risks/blocks that require confirmation.
  - Next steps (1-3 prioritized items).
- If blocked, summarize progress and ask a minimal question set (1-3 items) with a recommended
  default per question.

---

## 9. Review Checklist

> **Section Goal**: Provide a closing checklist for autonomous runs.

- Assumptions logged for all defaults.
- Evidence stored under `var/evidence/<tag>/`.
- SSOT counts updated after SSOT changes (SSOT-09).
- `revisit=true` entries reviewed and resolved.
