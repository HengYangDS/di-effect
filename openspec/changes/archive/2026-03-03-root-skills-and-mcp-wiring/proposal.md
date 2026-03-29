---
id: CHG-20260303-root-skills-and-mcp-wiring
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added four project-local skills under `skills/` with reusable workflows and references.
links:
  spec:
  decision:
ssot_refs: []
---

# Add Root-Level Skills And MCP Skills Wiring

---

## Summary

- Added four project-local skills under `skills/` with reusable workflows and references.
- Wired format policy to allow `skills/**/agents/openai.yaml` as sanctioned YAML.
- Aligned MCP examples and runtime defaults to use root `skills/` and canonical memory DB paths.
- Added tests for format-selection and MCP example sync behavior.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [skills/di-effect-feature-delivery/\*\*](../../../../skills/di-effect-feature-delivery)
- [skills/di-effect-ssot-doc-governance/\*\*](../../../../skills/di-effect-ssot-doc-governance)
- [skills/di-effect-control-plane-coordination/\*\*](../../../../skills/di-effect-control-plane-coordination)
- [skills/di-effect-mcp-profile-ops/\*\*](../../../../skills/di-effect-mcp-profile-ops)
- [packages/di-effect-tooling/src/di_effect_tooling/format/policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/format/policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py)
- [scripts/sync/sync_mcp_examples.py](../../../../scripts/sync/sync_mcp_examples.py)
- [tests/unit/di_effect_tooling/test_format_selection.py](../../../../tests/unit/di_effect_tooling/test_format_selection.py)
- [tests/unit/di_effect_tooling/test_mcp_config.py](../../../../tests/unit/di_effect_tooling/test_mcp_config.py)
- [tests/unit/scripts/test_sync_mcp_examples.py](../../../../tests/unit/scripts/test_sync_mcp_examples.py)
- [README.md](../../../../README.md)
- `docs/ssot/guides/reference/repo-layout.md`
- `docs/ssot/guides/reference/format-selection-guide.md`

---

## Spec Delta

- `docs/ssot/guides/reference/repo-layout.md`
- `docs/ssot/guides/reference/format-selection-guide.md`

---

## Risks

- None.

---

## Validation

- `python -m scripts.sync.sync_mcp_examples --check`
- `python -m scripts.run.run_policy --mode fast`
- `python -m scripts.run.run_compliance_report`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
