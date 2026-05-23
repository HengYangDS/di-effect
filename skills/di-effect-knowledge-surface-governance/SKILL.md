---
name: di-effect-knowledge-surface-governance
description: Govern di-effect knowledge surfaces such as SSOT docs, rules, runbooks, metadata, registration, naming, and gate discipline. Use when tasks modify docs/, docs/*.md, rules/, or runbook-linked documentation and need correct checks such as SSOT-01, SSOT-02, SSOT-03, SSOT-09, RUN-01, and RUN-16.
---

# DI Effect Knowledge Surface Governance

---

## Overview

Use this skill for documentation changes that must stay compliant with SSOT governance and repo lint
policy.

---

## Workflow

1. Classify document type before editing.
1. Treat [`docs/`](../../docs/README.md) as normative SSOT.
1. Treat [`rules/`](../../rules/README.md) as guidance entrypoints linked to SSOT.
1. Treat [`docs/studies/`](../../docs/studies/) as exploratory and non-normative.
1. Apply metadata and structure rules.
1. Keep required metadata blocks current (`Status`, `Last Updated`, `Reference map` where required).
1. Keep naming and index links consistent with local conventions.
1. Register new SSOT docs and keep registry/counts aligned.
1. If adding SSOT documents, update registry and run SSOT count sync checks.
1. Select checks by impact.
1. Run targeted SSOT checks for local edits.
1. Run `di-effect docs auto-blocks` when auto blocks drift only after `--help` imports cleanly;
   otherwise record the command-plane blocker and patch the governed source directly.
1. Run RUN-01 for cross-document or release-facing changes.
1. Prefer `di-effect policy run --profile fast-cached --working-tree-scope` before full policy runs.
1. Run docs build/link checks when publishing paths or Sphinx surfaces are affected.
1. Close with governance summary.
1. Report changed docs, checks executed, and unresolved review obligations.

---

## Decision Rules

- If a change modifies architecture contracts, update SSOT/ADR first.
- If a change is code-centric with minor docs updates, use `$di-effect-code-change-implementation`
  and run doc checks as part of closure.
- Prefer changed-scope policy loops before full policy to keep doc-governance triage tight.
- Keep docs native Markdown; avoid Sphinx/MyST directives in `.md`.
- Stop when registry, metadata, or generated auto-block ownership is unclear; identify the owner
  surface before editing prose.
- If a docs command fails during import, classify it as command-plane drift; use reachable
  governance checks rather than treating the doc edit as validated.

---

## References

- Doc-type and gate matrix:
  [references/doc_governance_reference.md](references/doc_governance_reference.md)
