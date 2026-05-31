---
apply: always
---

# Self-Review

Use this rule file for AI Assistant Self-Review only.

This file is a thin adapter for JetBrains AI Assistant review output. Canonical repo instructions
stay in [Agent Entry Points](../../AGENTS.md) and the linked repo surfaces below.

---

## Review priorities

- Report findings first, ordered by severity.
- Focus on bugs, behavioral regressions, contract breaks, unsafe assumptions, and missing tests.
- Prefer concrete file references and explain why the issue matters.
- Call out cases where changes drift from SSOT, ADRs, runbooks, or package boundaries.

---

## Repo-specific checks

- Verify changes still respect [Agent Entry Points](../../AGENTS.md) and the authority order there.
- Check whether public API or architecture changes should update SSOT or ADR docs first.
- Prefer repo-standard commands and gates over ad-hoc checks.
- Flag local-only or generated artifacts that should not become the basis for shared behavior.
- Flag any instruction, doc text, or automation that publishes `task/*` or `integration/*`; remote
  review must materialize `submit/*` instead of repurposing local-only branches in place.

---

## Output shape

- Start with findings.
- Keep summaries brief and secondary.
- If no findings are present, state that explicitly and mention residual risks or unverified areas.
