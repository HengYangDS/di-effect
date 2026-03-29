---
id: CHG-20260303-agents-config-loader-dedup
status: accepted
owner: unassigned
date: 2026-03-03
summary: Removed duplicated score/git config loading flow by introducing `_load_agent_config`.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-03 Agents Config Loader Dedup

---

## Summary

- Removed duplicated score/git config loading flow by introducing `_load_agent_config`.
- Reused shared loader `di_effect_tooling.config.files.load_config_mapping`
  instead of direct file-loader coupling.

- Kept tolerant fallback semantics:

  - explicit override TOML (if provided)
  - repo default path under `.config/tooling/agents/`
  - built-in defaults as final fallback

- Preserved lint-required docstring sections while avoiding redundant
  Notes/private-helper text.

**From Tests:**

- Extended `tests/unit/di_effect_cli/test_agents_core.py` with:

  - repo-default score config loading (`config_path=None`)
  - fallback behavior when override TOML is parse-invalid

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- None.

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
