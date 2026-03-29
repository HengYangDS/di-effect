---
name: di-effect-feature-delivery
description: Implement and refactor code in the di-effect monorepo with SSOT-first guardrails, package-boundary discipline, and required quality gates. Use when tasks change Python code under packages/, scripts/, tests/, examples/, or tools/, and require correct validation flow (RUN-01, RUN-10, RUN-90, RUN-91, RUN-92) plus compatibility constraints (Python 3.6-3.13).
---

# di-effect Feature Delivery

---

## Overview

Use this skill to deliver package-level changes without drifting from SSOT, runbook commands, and
repo quality policy.

---

## Workflow

1. Read baseline constraints before editing code.
1. Open [rules/agents/agents.md](../../rules/agents/agents.md),
   [rules/guidelines/quick_reference.md](../../rules/guidelines/quick_reference.md), and
   [docs/guides/reference/runbook-registry.md](../../docs/guides/reference/runbook-registry.md).

1. Define a narrow change envelope.
1. Keep package boundaries explicit; avoid cross-package private imports.
1. Keep generated outputs under `var/`; avoid new root artifacts.
1. Implement with compatibility discipline.
1. Preserve Python 3.6 compatibility constraints.
1. Keep public API changes aligned with SSOT/ADR updates first.
1. Validate incrementally, then harden before closure.
1. Use fast loop first (`RUN-11`, targeted pytest, or changed tests).
1. For policy-sensitive edits, run `python -m scripts.run.run_policy --mode fast --changed-only`
   before full gates.

1. Run quality gates required by impact level (see
   [Feature Delivery Reference](references/feature_delivery_reference.md)).

1. Summarize with evidence.
1. Report files changed, commands run, gate results, and unresolved risks.

---

## Decision Rules

- Prefer one package per change when possible; split larger cross-package work into explicit phases.
- If architecture contract or public API changes, update SSOT/ADR first, then code.
- Prefer changed-scope loops (`run_changed_tests`, `run_policy --changed-only`) before full-suite
  closure to reduce noisy reruns.

- If only [`docs/`](../../docs/README.md) are changed, use `$di-effect-ssot-doc-governance` instead.
- If task board claiming/releasing is the core need, use `$di-effect-control-plane-coordination`.

---

## References

- Command and gate matrix:
  [references/feature_delivery_reference.md](references/feature_delivery_reference.md)
