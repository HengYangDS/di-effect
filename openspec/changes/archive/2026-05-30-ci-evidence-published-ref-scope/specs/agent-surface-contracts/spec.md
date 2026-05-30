# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Remote CI Evidence Routes Runtime Residuals To Existing Skill Owners

Remote CI evidence mining MUST route hosted CI scheduler and runtime residuals to the existing CI
runtime parity skill instead of creating new skills or generic backlog rows.

#### Scenario: current public branch success evidence uses published refs

- GIVEN retained remote CI pipeline evidence exists under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND local remote-tracking refs `origin/dev` and `origin/master` resolve to current published SHAs
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN absence of a successful retained pipeline observation for each published public ref/SHA MUST
  emit an opportunity owned by `di-effect-ci-runtime-parity-diagnosis`
- AND the emitted source detail MUST use report labels `dev` and `master`
- AND unpublished local `dev` or `master` commits ahead of the remote-tracking refs MUST NOT create
  an impossible pre-push freshness residual
- AND the scanner MUST perform this check from local remote-tracking refs and retained evidence
  only, without calling hosted CI provider APIs
