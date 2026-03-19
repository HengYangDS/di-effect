---
id: CHG-20260319-control-plane-coordination-skill-alias-rollout
status: accepted
owner: unassigned
date: 2026-03-19
summary: Introduce control-plane coordination skill alias and switch active role templates/scripts to the neutral skill name.
links:
  spec:
  decision:
ssot_refs: []
---

# Control-plane coordination skill alias rollout

## Summary

- Add new skill package `skills/di-effect-control-plane-coordination/` based on existing
  coordination workflow content with neutral naming.
- Switch active role templates and bootstrap defaults from
  `di-effect-decp2-coordination` to `di-effect-control-plane-coordination`.
- Update skill opportunity runtime mapping and cross-skill references to point to the new name.
- Keep `di-effect-decp2-coordination` as a compatibility alias and mark it as transitional.

---

## Why

- Remove DECP-specific naming from active role/automation paths without breaking existing prompts.
- Preserve backward compatibility while steering new workflows to neutral control-plane naming.
- Reduce coupling between role model semantics and one historical implementation brand.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/scripts/test_bootstrap_agentic_team_workspace.py`
- `python -m scripts.maintenance.skill_opportunity_runtime --help`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- .config/tooling/agents/team/role-matrix.template.json
- scripts/ops/bootstrap_agentic_team_workspace.py
- scripts/maintenance/skill_opportunity_runtime.py
- skills/di-effect-control-plane-coordination/SKILL.md
- skills/di-effect-control-plane-coordination/agents/openai.yaml
- skills/di-effect-control-plane-coordination/references/decp2_command_reference.md
- skills/di-effect-agentic-team-bootstrap/SKILL.md
- skills/di-effect-feature-delivery/SKILL.md
- skills/di-effect-mcp-profile-ops/SKILL.md
- skills/di-effect-decp2-coordination/SKILL.md
- skills/di-effect-decp2-coordination/agents/openai.yaml

---

## Spec Delta

- None (naming and skill-alias routing only).

---

## Risks

- Low: command paths are unchanged; only default skill references move to a new alias.

---

## Rollback

- Restore skill references to `di-effect-decp2-coordination` and remove the alias skill directory.

---

## Migration Notes

- Existing prompts that mention `di-effect-decp2-coordination` remain valid.
- New templates and role bootstrap outputs now prefer `di-effect-control-plane-coordination`.

---

## Evidence

- `tests/unit/scripts/test_bootstrap_agentic_team_workspace.py`
- `tests/unit/scripts/test_skill_opportunity_runtime.py`
