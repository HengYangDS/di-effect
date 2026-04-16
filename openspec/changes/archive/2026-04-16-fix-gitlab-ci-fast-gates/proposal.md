# Proposal: Fix GitLab CI fast gates

## Why

`dev` fast CI exposed multiple regressions after GitLab validation entered the real gate path:
MCP/runtime bootstrap drift, local GitLab emulator drift, repo-root layout policy drift, and stale
CI governance artifacts. We need one tracked change that restores the documented CI contract and
keeps local/GitLab behavior aligned.

---

## What Changes

In scope:

- repair MCP repo-package installation so local internal dependencies install in stable order
- align local GitLab emulator bootstrap with the primary GitLab pipeline bootstrap
- harden GitLab validator backend selection against `GITLAB_HOST`/remote drift
- sync repo-root layout and CI governance artifacts required by the fast gate

Out of scope:

- changing CI semantics beyond the fast-gate bootstrap/validator/governance contract
- introducing new capability families outside the existing proof/runtime/repo governance surfaces

---

## Capabilities

### New Capabilities

### Modified Capabilities

- `proof-lane-execution`: subject=fast-gitlab-ci; reuse=reuse; change=fast GitLab CI validation
  MUST bootstrap the same required runtime tooling in hosted and emulated execution, MUST avoid
  choosing `glab` when `GITLAB_HOST`/remote drift makes it unusable, and MUST keep generated
  governance artifacts in sync with the fast gate; facet:lifecycle=validation,runtime;
  facet:surface=cli,docs; facet:execution=host,container; facet:consumer=agent,hybrid;
  facet:authority=official,repo-local

---

## Impact

- restores `scripts.run.run_ci_pipeline --mode fast` as the canonical fast gate path for GitLab
  readiness
- reduces repeat CI breakage from lockfile drift and validator environment drift
