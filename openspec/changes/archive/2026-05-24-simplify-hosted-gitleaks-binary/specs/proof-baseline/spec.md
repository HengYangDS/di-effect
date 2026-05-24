# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Hosted Secret Scan Scope Separates Commit And Historical Proofs

Hosted secret-scan proof lanes MUST block ordinary push and merge-request pipelines on changed
commit-range leaks while reserving full-repository historical secret scans for scheduled pipelines.

#### Scenario: ordinary hosted CI scans the changed commit range

- GIVEN a hosted GitHub Actions or GitLab pipeline runs for a push or merge request
- WHEN the `gitleaks` job executes
- THEN the job MUST run a gitleaks binary scan over the available changed commit range
- AND the job MUST NOT run the full-repository gitleaks scan

#### Scenario: scheduled hosted CI keeps full-repository secret coverage

- GIVEN a hosted GitHub Actions or GitLab pipeline runs from the schedule trigger
- WHEN the `gitleaks` job executes
- THEN the job MUST run the full-repository gitleaks binary scan
- AND the job MUST keep the gitleaks binary JSON report path available for artifacts

#### Scenario: hosted gitleaks uses thin binary bootstrap

- GIVEN a hosted GitHub Actions or GitLab pipeline runs for a push, merge request, or schedule
- WHEN the `gitleaks` job prepares its runtime
- THEN the job MUST NOT install the full repository development dependency lock
- AND the job MUST NOT install pre-commit for hosted secret scanning
- AND the job MUST install only the system tools and gitleaks binary needed for secret scanning

#### Scenario: GitLab gitleaks does not write shared dependency or policy caches

- GIVEN hosted GitLab runs the `gitleaks` job
- WHEN the job completes
- THEN the job MUST NOT inherit the global dependency cache
- AND the job MUST NOT inherit the global policy-result cache
- AND the job MUST NOT run the global policy-cache finalizer

## RENAMED Requirements

### Requirement: Hosted Secret Scan Scope Separates Commit And Historical Proofs

- FROM: ordinary hosted gitleaks uses thin bootstrap
- TO: hosted gitleaks uses thin binary bootstrap
- Reason: The hosted lane no longer has a Python/pre-commit branch, so the scenario covers ordinary
  and scheduled hosted gitleaks bootstrap through one binary mechanism.
