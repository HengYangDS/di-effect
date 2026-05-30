---
name: di-effect-code-change-implementation
description: Implement and refactor code changes in the di-effect monorepo with SSOT-first guardrails, module-layout normalization, package-boundary discipline, and required quality gates. Use when tasks change Python code under packages/, tests/, examples/, tools/, or .githooks/, and require correct validation flow (governed-python, module-layout, RUN-01, RUN-10, RUN-90, RUN-91, RUN-92) plus compatibility constraints (Python 3.12-3.14).
---

# DI Effect Code Change Implementation

---

## Overview

Use this skill to deliver package-level changes without drifting from SSOT, runbook commands, and
repo quality policy.

---

## Workflow

1. Read baseline constraints before editing code.
1. Open [rules/agents/agents.md](../../rules/agents/agents.md),
   [rules/guidelines/decision/quick-reference.md][guide-quick-reference], and
   [docs/guides/reference/runbook-registry.md][runbook-registry].
1. Define a narrow change envelope.
1. Keep package boundaries explicit; avoid cross-package private imports.
1. For new Python files, use `di-effect repo scaffold module <path>` only after
   `di-effect repo scaffold module --help` imports cleanly; otherwise create the smallest
   module-layout-compliant skeleton and normalize with
   `di-effect repo normalize module-layout --apply --changed-only` before validation.
1. Keep generated outputs under `var/`; avoid new root artifacts.
1. Implement with compatibility discipline.
1. Preserve Python 3.12 epoch constraints.
1. Keep public API changes aligned with SSOT/ADR updates first.
1. Do not add `__all__` or Exports sections in concrete modules outside approved compatibility
   boundaries; package roots stay declaration-only.
1. Validate incrementally, then harden before closure.
1. For Python edits, run the module governance loop before broader policy gates:
   `di-effect repo normalize module-layout --apply --changed-only`,
   `di-effect repo check layout governed-python --changed-only`,
   `di-effect repo check layout python-blank-lines --changed-only`, then
   `di-effect repo check layout module-layout --changed-only --no-cache`.
1. Verify any newly cited public command with `--help` before embedding it in docs, skills, or
   runbooks.
1. Use fast loop first (`RUN-11`, targeted pytest, or changed tests).
1. For policy-sensitive edits, run `di-effect policy run --profile fast-cached --working-tree-scope`
   before full gates.
1. Run quality gates required by impact level (see
   [Code Change Implementation Reference](references/feature_delivery_reference.md)).
1. Summarize with evidence.
1. Report files changed, commands run, gate results, and unresolved risks.

---

## Decision Rules

- Prefer one package per change when possible; split larger cross-package work into explicit phases.
- If architecture contract or public API changes, update SSOT/ADR first, then code.
- Public API additions require registry ownership; do not add `__all__`, Exports sections, alias
  shells, or package-root forwarding as a shortcut around private module boundaries.
- Cross-package callers must not use imported `_private` attributes. Promote a public semantic leaf
  in the owning module instead.
- Prefer changed-scope loops (`di-effect test changed --working-tree-scope`,
  `di-effect policy run --profile fast-cached --working-tree-scope`) before full-suite closure to
  reduce noisy reruns.
- If only [`docs/`](../../docs/README.md) are changed, use `$di-effect-knowledge-surface-governance`
  instead.
- If task board claiming/releasing is the core need, use
  `$di-effect-control-plane-task-coordination`.
- If a command-plane change leaves a public command import-broken, treat that as a blocking
  regression for any skill or runbook that cites the command.

---

## References

- Command and gate matrix:
  [references/feature_delivery_reference.md](references/feature_delivery_reference.md)

[guide-quick-reference]: ../../rules/guidelines/decision/quick-reference.md
[runbook-registry]: ../../docs/guides/reference/runbook-registry.md
