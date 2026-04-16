# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Hosted GitLab Policy-Proof Bootstrap Stays Repo-Local And Governance-Safe

Hosted GitLab `policy`, `precommit`, and `gitleaks` proof lanes that run on clean Linux runners MUST bootstrap repo-local runtime inputs through tracked repository surfaces and MUST keep transient runner residue outside repo-visible governance scans.

#### Scenario: hosted policy bootstrap installs unpublished repo packages from the local worktree

- GIVEN the hosted GitLab `policy` lane runs `python -m scripts.sync.sync_local_mcp_config --ensure-venv` on a clean runner
- WHEN the MCP runtime venv installs the tracked repo package set
- THEN the tracked runtime override MUST include every unpublished repo-local dependency required by
  `di-effect-tooling` and `di-effect-cli`
- AND the lane MUST resolve those dependencies from the local worktree instead of attempting to
  download unpublished packages from external indexes

#### Scenario: hosted precommit bootstrap keeps transient package caches outside repo-visible scans

- GIVEN the hosted GitLab `precommit` lane provisions pip or uv caches on a clean runner
- WHEN repo-root layout and governed Python scans evaluate the working tree
- THEN transient package caches MUST live under tracked generated-artifact paths rather than
  repo-root cache directories
- AND the lane MUST NOT fail only because third-party cache contents appear as repo-visible source
  inputs

#### Scenario: hosted gitleaks range scans honor tracked approved false positives narrowly

- GIVEN the hosted GitLab `gitleaks` lane scans the resolved commit range
- AND approved false positives are tracked in `.gitleaksignore`
- WHEN the scan encounters those exact approved fingerprints
- THEN it MUST suppress only the tracked fingerprints
- AND it MUST continue to fail on unapproved findings in the same commit range
