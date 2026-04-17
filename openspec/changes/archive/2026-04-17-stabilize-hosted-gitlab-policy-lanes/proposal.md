# Proposal: Stabilize hosted GitLab policy lanes

---

## Why

Hosted GitLab `policy`, `precommit`, and `gitleaks` proof lanes are failing on clean runners for
bootstrap reasons that the local emulator path does not surface. The hosted `policy` lane creates
an MCP venv from tracked runtime overrides, but the tracked repo package set omitted local
`di-effect-contracts`, so `di-effect-tooling` fell back to an external lookup for an unpublished
dependency.

Hosted `precommit` also materializes pip and uv caches under repo-root `.cache/*`, which makes
repo-root and Python-scan governance checks inspect third-party cache contents as if they were
repository sources. The same hosted proof surface then stops on approved false positives in the
policy registry because the tracked gitleaks fingerprint allowlist is incomplete.

After those three bootstrap failures are cleared, the hosted `policy` lane advances into the
repo-local MCP smoke wrapper and fails again because the GitLab job passes repository-specific
diff-scope flags that the generic `di_effect_tooling.mcp smoke` CLI does not understand. The same
diff-to-service rule set also overreaches into local YouTrack wrapper-only maintenance scripts while
missing normalized `.config/tooling/mcp/*` config paths after git-diff normalization.

---

## What Changes

In scope:

- add the missing repo-local MCP package dependency required by hosted policy proof bootstrap
- move hosted GitLab pip and uv caches to generated `var/cache/*` paths that stay outside
  repo-visible governance scans
- record the approved policy-registry gitleaks false positives in the tracked fingerprint allowlist
- remove the alias-shim residue in `scripts/run/run_youtrack_admin_recovery.py` so fast pre-commit
  stays compliant
- translate hosted MCP diff-scope flags inside `scripts/run/run_mcp_smoke.py` into generic
  `--servers` arguments before calling `di_effect_tooling.mcp smoke`
- align MCP service-evidence scope so normalized `.config/tooling/mcp/*` changes still require
  `mcp-core` proof, while hosted CI only requires live-`youtrack` smoke when explicit
  `YOUTRACK_MCP_*` env is configured and local `run_youtrack_*` helper-wrapper edits do not force
  it otherwise
- keep `scripts/checks/check_mcp_service_invocations.py` type-fast clean so hosted policy proof can
  re-run changed-file `mypy` without implicit `Any` leakage from timestamp normalization
- keep hosted break-glass evidence bypass tests aligned with the same provider-gating contract so
  CI only exercises bypass once explicit `YOUTRACK_MCP_*` config is present

Out of scope:

- changing GitHub Actions hosted proof lanes
- publishing monorepo internal packages to an external package index just to satisfy hosted CI
- redesigning the MCP runtime/package model beyond the missing repo package declaration
- changing the broader work-tracking provider policy beyond hosted proof-lane evidence scope

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitlab-policy-proof-bootstrap; reuse=extend;
  change=hosted GitLab policy, precommit, and gitleaks proof lanes MUST bootstrap repo-local
  runtime inputs without unpublished-package lookups, repo-visible cache residue, untracked
  approved false positives, or wrapper/generic CLI scope mismatches; facet:lifecycle=validation,runtime;
  facet:authority=repo-local

---

## Impact

- `.config/tooling/mcp/runtime.toml`
- `.gitlab-ci.yml`
- `.gitleaksignore`
- `scripts/run/run_youtrack_admin_recovery.py`
- `scripts/run/run_mcp_smoke.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/mcp_service_scope.py`
- `scripts/checks/check_mcp_service_invocations.py`
