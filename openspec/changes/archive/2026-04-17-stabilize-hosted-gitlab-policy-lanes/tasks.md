# Tasks: Stabilize hosted GitLab policy lanes

---

## Status

- State: archived
- Progress: 16/16 completed
- Last Updated: 2026-04-17

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the slice is limited to hosted GitLab `policy`, `precommit`, and `gitleaks`
  proof-lane stabilization.
- [x] 0.2 Route the behavior change to `proof-lane-execution`.
- [x] 0.3 Record the design choice to reuse tracked repo-local bootstrap surfaces instead of adding
  a parallel GitLab workflow.

---

## Implementation

- [x] 1.1 Add `di-effect-contracts` to the tracked MCP runtime repo package set.
- [x] 1.2 Move hosted GitLab pip and uv caches to `var/cache/*`.
- [x] 1.3 Record the approved policy-registry gitleaks false-positive fingerprints.
- [x] 1.4 Remove the alias-shim residue from `scripts/run/run_youtrack_admin_recovery.py`.
- [x] 1.5 Align hosted MCP smoke diff-scope handling and evidence-service mapping with the current
  hosted GitLab proof surface.
- [x] 1.6 Keep `scripts/checks/check_mcp_service_invocations.py` type-fast clean for hosted changed-file
  mypy proof.

---

## Validation

- [x] 2.1 Run targeted `sync_local_mcp_config --ensure-venv` validation against a temp target.
- [x] 2.2 Run targeted `ruff` / alias-shim validation for `run_youtrack_admin_recovery.py`.
- [x] 2.3 Run local pre-commit `gitleaks` validation.
- [x] 2.4 Run raw `gitleaks detect --log-opts` over the hosted GitLab commit range.
- [x] 2.5 Run targeted MCP diff-scope and evidence-service regression tests.
- [x] 2.6 Align hosted-CI break-glass bypass regression tests with explicit `YOUTRACK_MCP_*`
  provider gating.
- [x] 2.7 Publish the follow-up and confirm hosted GitLab `policy`, `precommit`, and `gitleaks`
  lanes pass.
