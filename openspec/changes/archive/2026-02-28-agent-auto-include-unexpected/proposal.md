---
id: CHG-20260228-agent-auto-include-unexpected
status: accepted
owner: unassigned
date: 2026-02-28
summary: Add DECP-2 git config support for auto-including unrelated and untracked changes during commit planning.
links:
  spec:
  decision:
ssot_refs: []
---

# Agents: auto-include unexpected changes

---

## Summary

- Add DECP-2 git config support for auto-including unrelated and untracked changes during commit
  planning.

- Update autonomy and coordination guidance to keep/include unexpected changes in multi-agent runs.
- Document the behavior in the autonomous execution SSOT protocol.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-cli/](../../../../packages/di-effect-cli)
- [.config/tooling/agents/](../../../../.config/tooling/agents)
- [rules/agents/](../../../../rules/agents)
- docs/ssot/guides/reference/

---

## Spec Delta

- DECP-2 commit planning can auto-expand candidates with unrelated and untracked changes when
  configured.

- Multi-agent execution keeps/includes unexpected changes when safe and logs assumptions.

---

## Risks

Low to medium. Auto-including unrelated/untracked changes can widen commit scope; `max_files` and
`max_lines` limits still apply.

---

## Validation

- python -m scripts.run.run_policy --mode fast
- python -m scripts.sync.update_design_doc_counts

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
