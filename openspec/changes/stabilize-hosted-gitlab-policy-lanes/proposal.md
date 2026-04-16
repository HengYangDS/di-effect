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

---

## What Changes

In scope:

- add the missing repo-local MCP package dependency required by hosted policy proof bootstrap
- move hosted GitLab pip and uv caches to generated `var/cache/*` paths that stay outside
  repo-visible governance scans
- record the approved policy-registry gitleaks false positives in the tracked fingerprint allowlist
- remove the alias-shim residue in `scripts/run/run_youtrack_admin_recovery.py` so fast pre-commit
  stays compliant

Out of scope:

- changing GitHub Actions hosted proof lanes
- publishing monorepo internal packages to an external package index just to satisfy hosted CI
- redesigning the MCP runtime/package model beyond the missing repo package declaration

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitlab-policy-proof-bootstrap; reuse=extend;
  change=hosted GitLab policy, precommit, and gitleaks proof lanes MUST bootstrap repo-local
  runtime inputs without unpublished-package lookups, repo-visible cache residue, or untracked
  approved false positives; facet:lifecycle=validation,runtime; facet:authority=repo-local

---

## Impact

- `.config/tooling/mcp/runtime.toml`
- `.gitlab-ci.yml`
- `.gitleaksignore`
- `scripts/run/run_youtrack_admin_recovery.py`
