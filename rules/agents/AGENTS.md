# Agent Guide

Purpose: execution entrypoint for agents working in this repo. This file defines how to operate, not
the architecture itself. For engineering principles and system contracts, use SSOT and
[rules/guidelines.md](../guidelines.md) (content under [rules/guidelines/](../guidelines/)).

## Scope

- Repo root: current checkout root (do not hardcode machine-local absolute paths).
- Mission: keep the DI + Effect contracts stable while extending the data-platform ecosystem through
  well-scoped packages.
- Package boundaries: core stays minimal; extension-only features belong in extension packages
  unless an ADR explicitly moves them into core.
- Repo hygiene and layout: follow
  [docs/ssot/guides/reference/06_REPO_LAYOUT.md](../../docs/ssot/guides/reference/06_REPO_LAYOUT.md).

---

## Authority Order

1. SSOT: [docs/ssot/](../../docs/ssot/)
1. ADRs: [docs/ssot/adr/](../../docs/ssot/adr/)
1. Rules: [rules/](../) (this file is the agent entrypoint)
1. Local conventions

If conflicts exist, obey the highest authority.

---

## Required Reading (SSOT-first)

1. [rules/README.md](../README.md)
1. [rules/agents/AGENTS.md](./AGENTS.md) (this file)
1. [rules/agents/AUTONOMY.md](./AUTONOMY.md)
1. [rules/agents/COORDINATION.md](./COORDINATION.md)
1. [rules/guidelines.md](../guidelines.md)
1. [docs/ssot/README.md](../../docs/ssot/README.md)
1. [docs/ssot/adr/ADR_INDEX.md](../../docs/ssot/adr/ADR_INDEX.md)
1. [docs/ssot/guides/reference/06_REPO_LAYOUT.md](../../docs/ssot/guides/reference/06_REPO_LAYOUT.md)
1. [docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md](../../docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md)
1. [docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md](../../docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md)

---

## Execution Baselines

- Baseline first: read relevant SSOT/ADR and existing code before changing design.
- Evidence required: cite concrete files or sections for decisions and refactors.
- Stop when evidence conflicts or is missing; do not improvise.
- Preserve established patterns unless the user explicitly requests change.

---

## Autonomy and Reporting

- Follow defaults and output requirements in [rules/agents/AUTONOMY.md](./AUTONOMY.md).
- Use
  [docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md](../../docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md)
  for SSOT protocol.
- Store evidence under `var/evidence/<tag>/` when required.
- When providing planning guidance or Next Steps, present a complete multi-phase plan for the
  remaining scope (short-, mid-, long-term) rather than a single incremental step. Keep it concrete
  and actionable, but holistic (dependencies, sequencing, and validation).
- Ensure each response includes a comprehensive Next Steps section, even if work is complete; cover
  verification, follow-on improvements, and release/ops considerations where relevant.

---

## Coordination (Control Plane)

- Control-plane coordination is the standard multi-agent workflow; see
  [rules/agents/COORDINATION.md](./COORDINATION.md).
- Seat model: 1 Human + 1 Coordinator + 6 Core worker seats + 2 Expansion worker seats.
- `OpenSpec` owns normative change modeling; `YouTrack` owns executable task state.
- `var/tools/agents/` is a local auxiliary runtime surface (leases, telemetry, convenience views),
  not the normative or execution SSOT.

---

## Change Boundaries

- Do not add new top-level directories without SSOT approval.
- Update SSOT/ADR before code when changing public APIs or architecture contracts.
- Keep changes MECE; avoid duplicating facts across docs.

---

## Engineering Guidance

- Engineering principles and decision frameworks live in [rules/guidelines.md](../guidelines.md).
- Core architecture contracts live in SSOT; do not restate them here.
