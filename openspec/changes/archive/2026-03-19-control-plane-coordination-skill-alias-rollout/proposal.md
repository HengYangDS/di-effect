---
id: CHG-20260319-control-plane-coordination-skill-alias-rollout
status: accepted
owner: unassigned
date: 2026-03-19
summary: Finalize control-plane coordination naming by removing the legacy legacy control-plane alias skill and normalizing active references.
links:
  spec:
  decision:
ssot_refs: []
---

# Control-plane coordination skill alias rollout

---

## Summary

- Add new skill package `skills/di-effect-control-plane-coordination/` based on existing
  coordination workflow content with neutral naming.

- Switch active role templates and bootstrap defaults from
  `di-effect-decp2-coordination` to `di-effect-control-plane-coordination`.

- Update skill opportunity runtime mapping and cross-skill references to point to the new name.
- Remove `di-effect-decp2-coordination` compatibility alias files after migration.

---

## Why

- Remove legacy control-plane-specific naming from active role/automation paths and avoid dead links.
- Complete migration to a single active skill name for control-plane coordination.
- Reduce coupling between role model semantics and one historical implementation brand.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/scripts/test_bootstrap_agentic_team_workspace.py`
- `python -m scripts.maintenance.skill_opportunity_runtime --help`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [.config/tooling/agents/team/role-matrix.template.json](../../../../.config/tooling/agents/team/role-matrix.template.json)
- [scripts/ops/bootstrap_agentic_team_workspace.py](../../../../scripts/ops/bootstrap_agentic_team_workspace.py)
- [scripts/maintenance/skill_opportunity_runtime.py](../../../../scripts/maintenance/skill_opportunity_runtime.py)
- [skills/di-effect-control-plane-coordination/SKILL.md](../../../../skills/di-effect-control-plane-coordination/SKILL.md)
- skills/di-effect-control-plane-coordination/agents/openai.yaml
- [skills/di-effect-control-plane-coordination/references/control_plane_command_reference.md](../../../../skills/di-effect-control-plane-coordination/references/control_plane_command_reference.md)
- [skills/di-effect-agentic-team-bootstrap/SKILL.md](../../../../skills/di-effect-agentic-team-bootstrap/SKILL.md)
- [skills/di-effect-feature-delivery/SKILL.md](../../../../skills/di-effect-feature-delivery/SKILL.md)
- [skills/di-effect-mcp-profile-ops/SKILL.md](../../../../skills/di-effect-mcp-profile-ops/SKILL.md)
- docs/local-first-decoupling-blueprint/bp-004-implementation-program-and-legacy-erasure.md

---

## Spec Delta

- None (naming and skill-alias routing only).

---

## Risks

- Low: command paths are unchanged; only legacy skill alias references are removed.

---

## Rollback

- Restore the removed legacy skill alias files and old reference names.

---

## Migration Notes

- Existing prompts should switch to `di-effect-control-plane-coordination`.
- New templates and role bootstrap outputs use `di-effect-control-plane-coordination` only.

---

## Evidence

- [tests/unit/scripts/test_bootstrap_agentic_team_workspace.py](../../../../tests/unit/scripts/test_bootstrap_agentic_team_workspace.py)
- `tests/unit/scripts/test_skill_opportunity_runtime.py`
