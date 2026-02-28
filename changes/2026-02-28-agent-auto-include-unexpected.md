# Agents: auto-include unexpected changes

## Date

2026-02-28

---

## Summary

- Add ACP-2 git config support for auto-including unrelated changes during commit planning.
- Update autonomy and coordination guidance to keep/include unexpected changes in multi-agent runs.
- Document the behavior in the autonomous execution SSOT protocol.

---

## Impacted Modules

- packages/di-effect-cli/
- .config/tooling/agents/
- rules/agents/
- docs/ssot/guides/reference/

---

## Spec Delta

- ACP-2 commit planning can auto-expand candidates with unrelated changes when configured.
- Multi-agent execution keeps/includes unexpected changes when safe and logs assumptions.

---

## Risks

Low to medium. Auto-including unrelated changes can widen commit scope; `max_files`/`max_lines`
limits still apply and untracked files remain blocked unless explicitly enabled.

---

## Validation

- python -m scripts.run.run_policy --mode fast
- python -m scripts.sync.update_design_doc_counts

---

## Migration Notes

None.
