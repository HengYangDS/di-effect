# Tasks: Stabilize hosted GitLab policy lanes

---

## Status

- State: in-progress
- Progress: 11/12 completed
- Last Updated: 2026-04-16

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

---

## Validation

- [x] 2.1 Run targeted `sync_local_mcp_config --ensure-venv` validation against a temp target.
- [x] 2.2 Run targeted `ruff` / alias-shim validation for `run_youtrack_admin_recovery.py`.
- [x] 2.3 Run local pre-commit `gitleaks` validation.
- [x] 2.4 Run raw `gitleaks detect --log-opts` over the hosted GitLab commit range.
- [ ] 2.5 Publish the follow-up and confirm hosted GitLab `policy`, `precommit`, and `gitleaks`
  lanes pass.
