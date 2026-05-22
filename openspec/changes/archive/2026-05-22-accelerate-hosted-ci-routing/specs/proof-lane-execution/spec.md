# Delta for Proof Lane Execution

---

## ADDED Requirements

### Requirement: Hosted CI Heavy Lanes Are Path-Aware And Non-Serialized

Hosted CI proof lanes MUST preserve an always-on safety floor while allowing heavyweight lanes to
avoid unrelated startup work and artificial policy-stage serialization.

#### Scenario: GitLab heavy lanes skip unrelated push diffs before runner startup

- GIVEN a hosted GitLab push or merge-request pipeline changes only paths outside a heavyweight
  lane's declared impact scope
- WHEN GitLab creates the pipeline
- THEN the heavyweight lane MUST be excluded by job-level path rules before runner startup
- AND `policy`, `precommit`, and `gitleaks` MUST remain present as the always-on safety floor

#### Scenario: GitLab conservative sources run full heavy proof

- GIVEN a hosted GitLab schedule, manual/API/triggered run, or tag pipeline
- WHEN GitLab evaluates heavyweight lane rules
- THEN the heavyweight lanes MUST run without depending on changed-path matches
- AND this conservative behavior MUST remain visible in the hosted YAML

#### Scenario: GitLab independent heavy lanes do not wait for policy stage completion

- GIVEN a hosted GitLab heavyweight lane does not consume policy artifacts
- WHEN the pipeline is created for an in-scope diff
- THEN the lane MAY start immediately through an explicit empty `needs` dependency set
- AND stage ordering MUST remain descriptive rather than a hidden dependency contract

#### Scenario: GitHub independent proof lanes avoid policy-only dependencies

- GIVEN a hosted GitHub proof lane does not consume policy artifacts
- WHEN the workflow is created
- THEN the lane MUST NOT declare `needs: policy` solely for sequencing
- AND same-ref obsolete workflow runs MAY be cancelled to reduce stale CI load

#### Scenario: Hosted Python bootstrap prefers tracked locks

- GIVEN a hosted Python proof lane runs on an interpreter compatible with the tracked dev lock
- WHEN the lane installs repository dev dependencies
- THEN it SHOULD install from `.config/requirements/requirements-dev.lock`
- AND runtime readiness checks MUST still validate the command-plane toolchain after installation
