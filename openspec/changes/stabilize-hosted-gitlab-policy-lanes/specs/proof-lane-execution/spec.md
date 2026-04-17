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

#### Scenario: hosted MCP smoke translates repo-local diff flags into generic server selection

- GIVEN the hosted GitLab `policy` lane invokes `python -m scripts.run.run_mcp_smoke` with
  `--required-services-from-diff` and optional `--base` / `--head` arguments
- WHEN the wrapper resolves changed repository paths for the current proof slice
- THEN it MUST translate repo-local diff-scope flags into the generic
  `python -m di_effect_tooling.mcp smoke --servers ...` invocation surface
- AND it MUST NOT forward unsupported repo-local flags directly into the generic MCP CLI
- AND if the diff does not require any MCP-sensitive services, it MUST skip smoke successfully

#### Scenario: hosted evidence scope keeps MCP-core config coverage while excluding unconfigured YouTrack runtimes

- GIVEN changed paths include normalized tracked MCP config paths such as
  `config/tooling/mcp/runtime.toml`
- WHEN hosted proof resolves required MCP services from the git diff
- THEN it MUST require the `mcp-core` service expansion
- AND GIVEN the diff only touches `scripts/run/run_youtrack_admin_recovery.py`
- THEN hosted proof MUST NOT require live `youtrack` smoke solely because of that wrapper-only
  helper edit
- AND GIVEN hosted CI changed paths include tracked `youtrack` work-tracking surfaces
- AND the hosted environment does not provide explicit `YOUTRACK_MCP_URL` and
  `YOUTRACK_MCP_AUTH_HEADER`
- THEN hosted proof MUST skip live `youtrack` smoke and evidence requirements for that slice
- AND GIVEN the hosted environment does provide those explicit MCP env values
- THEN hosted proof MUST require recent `youtrack` evidence for the same changed scope

#### Scenario: hosted MCP evidence checker stays type-fast clean for changed-file proof

- GIVEN the hosted GitLab `policy` lane runs changed-file `python -m scripts.run.run_mypy`
- AND the changed scope includes `scripts/checks/check_mcp_service_invocations.py`
- WHEN `_parse_timestamp` normalizes MCP event timestamps through the compatibility datetime helper
- THEN the implementation MUST preserve an explicit `datetime` type through UTC normalization
- AND it MUST NOT rely on implicit `Any` propagation that would fail hosted `type-fast` proof

#### Scenario: hosted break-glass bypass only activates after explicit YouTrack MCP config

- GIVEN the hosted GitLab `policy` lane runs under CI provider env such as `GITLAB_CI=1`
- AND the changed scope only requires `youtrack`
- WHEN the environment does not provide explicit `YOUTRACK_MCP_URL` and
  `YOUTRACK_MCP_AUTH_HEADER`
- THEN hosted proof MUST skip before break-glass bypass handling for that slice
- AND GIVEN the same hosted proof does provide those explicit MCP env values
- AND `DI_EFFECT_ALLOW_MCP_SERVICE_BYPASS=1` with a non-empty bypass reason is set
- THEN the proof MAY emit the tracked bypass audit event and succeed for the missing `youtrack`
  evidence
