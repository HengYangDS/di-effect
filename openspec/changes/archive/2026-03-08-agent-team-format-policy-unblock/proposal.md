---
id: CHG-20260308-agent-team-format-policy-unblock
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Unblock format-selection policy for agent-team templates by migrating curated skills to an approved text location and allowlisting role-matrix JSON.
links:
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
spec: openspec/specs/README.md#agentic-oriented
ssot_refs:

  - .config/tooling/repo/format_selection.toml
  - .config/requirements/skills.curated.txt
  - scripts/ops/bootstrap_agentic_team_workspace.py
---

# Agent Team Format Policy Unblock

---

## Summary

This change removes policy-gate friction for unattended commits by aligning agent-team template
artifacts with the repository format-selection contract.

---

## Why

- The curated skills file previously lived under `.config/tooling/agents/team/` and violated
  plain-text location policy.

- The role-matrix JSON template existed as a stable machine contract but was not explicitly
  allowlisted.

- Unattended pipelines were blocked by `check-format-selection`, causing avoidable operational
  stalls.

---

## Impacted Modules

- [.config/requirements/](../../../../.config/requirements)
- [.config/tooling/agents/team/](../../../../.config/tooling/agents/team)
- [.config/tooling/repo/format_selection.toml](../../../../.config/tooling/repo/format_selection.toml)
- [scripts/ops/bootstrap_agentic_team_workspace.py](../../../../scripts/ops/bootstrap_agentic_team_workspace.py)

---

## Spec Delta

- Keeps OpenSpec docs-first governance unchanged.
- Hardens execution reliability by removing format-policy false negatives from team bootstrap paths.

---

## Risks

- Consumers that hardcoded the previous curated-skills file path need to follow the updated default
  path.

- Future template files may regress if format policy and template layout diverge again.

---

## Validation

- `python -m scripts.checks.check_format_selection`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_compliance_report --check`
- `python -m scripts.checks.check_spec_deltas`

---

## Migration Notes

- Curated skills source-of-truth path is now `.config/requirements/skills.curated.txt`.
- Team template README and bootstrap defaults are updated to the new path.

---

## Evidence

- Added: `.config/requirements/skills.curated.txt`
- Updated: `.config/tooling/agents/team/README.md`
- Updated: `.config/tooling/repo/format_selection.toml`
- Updated: `scripts/ops/bootstrap_agentic_team_workspace.py`

---

## Rollback

- Restore the previous curated-skills path and revert script/readme updates.
- Remove the JSON allowlist addition if the role matrix template is migrated to another
  policy-compliant format.
