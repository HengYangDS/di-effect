---
id: CHG-20260320-gitlab-compat-profile-doc-scope
status: accepted
owner: unassigned
date: 2026-03-20
summary: Retire legacy gitlab-first compatibility profile across MCP assembly, policy guards, and tests.
links:
  spec:
  decision:
ssot_refs: []
---

# GitLab Compatibility Profile Retirement

---

## Summary

- Kept `agentic-team-gitlab` as the only supported GitLab profile path.
- Removed `gitlab-first` from MCP assembly contract/profile selection.
- Removed legacy references from policy guardrails and unit tests.

---

## Why

- Complete migration away from legacy profile names in active code paths.
- Keep profile policy guardrails aligned with the current canonical profile set.
- Reduce future maintenance and avoid split-profile behavior drift.

---

## Validation

- `python -m pytest -q --no-cov tests/unit/di_effect_tooling/test_mcp_assembly.py tests/unit/di_effect_tooling/test_mcp_cli.py tests/unit/scripts/test_bootstrap_agentic_team_workspace.py tests/unit/scripts/test_check_work_tracking_provider_contract.py tests/unit/scripts/test_run_agentic_workflow.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [.config/tooling/mcp/assembly.toml](../../../../.config/tooling/mcp/assembly.toml)
- [scripts/checks/check_policy_ssot_guard.py](../../../../scripts/checks/check_policy_ssot_guard.py)
- [scripts/checks/check_work_tracking_provider_contract.py](../../../../scripts/checks/check_work_tracking_provider_contract.py)
- [tests/unit/di_effect_tooling/test_mcp_assembly.py](../../../../tests/unit/di_effect_tooling/test_mcp_assembly.py)
- [tests/unit/di_effect_tooling/test_mcp_cli.py](../../../../tests/unit/di_effect_tooling/test_mcp_cli.py)
- [tests/unit/scripts/test_bootstrap_agentic_team_workspace.py](../../../../tests/unit/scripts/test_bootstrap_agentic_team_workspace.py)
- [tests/unit/scripts/test_check_work_tracking_provider_contract.py](../../../../tests/unit/scripts/test_check_work_tracking_provider_contract.py)
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)

---

## Spec Delta

- None (configuration, checks, and test cleanup only).

---

## Risks

- Low: local scripts that still pass `--mcp-profile gitlab-first` will fail fast and must switch to `agentic-team-gitlab`.

---

## Rollback

- Reintroduce compatibility profile in assembly plus check/test coverage if rollback is required.

---

## Migration Notes

- Compatibility profile has been retired; use `agentic-team-gitlab` for GitLab work-tracking workflows.

---

## Evidence

- `python -m pytest -q --no-cov tests/unit/di_effect_tooling/test_mcp_assembly.py tests/unit/di_effect_tooling/test_mcp_cli.py tests/unit/scripts/test_bootstrap_agentic_team_workspace.py tests/unit/scripts/test_check_work_tracking_provider_contract.py tests/unit/scripts/test_run_agentic_workflow.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`
