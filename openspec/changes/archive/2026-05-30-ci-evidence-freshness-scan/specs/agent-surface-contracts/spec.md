# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Remote CI Evidence Routes Runtime Residuals To Existing Skill Owners

Remote CI evidence mining MUST route hosted CI scheduler and runtime residuals to the existing CI
runtime parity skill instead of creating new skills or generic backlog rows.

#### Scenario: current public branch success evidence must be retained

- GIVEN retained remote CI pipeline evidence exists under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND local public refs `dev` and `master` resolve to current SHAs
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN absence of a successful retained pipeline observation for each current ref/SHA MUST emit an
  opportunity owned by `di-effect-ci-runtime-parity-diagnosis`
- AND the emitted source detail MUST name each missing public ref and short SHA
- AND a subsequent successful retained pipeline observation for the same ref/SHA MUST close that
  freshness residual
- AND the scanner MUST perform this check from local refs and retained evidence only, without
  calling hosted CI provider APIs
