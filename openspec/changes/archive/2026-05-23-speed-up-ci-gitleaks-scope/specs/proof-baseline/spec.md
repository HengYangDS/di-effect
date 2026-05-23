# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Hosted Secret Scan Scope Separates Commit And Historical Proofs

Hosted secret-scan proof lanes MUST block ordinary push and merge-request pipelines on changed
commit-range leaks while reserving full-repository historical secret scans for scheduled pipelines.

#### Scenario: ordinary hosted CI scans the changed commit range

- GIVEN a hosted GitHub Actions or GitLab pipeline runs for a push or merge request
- WHEN the `gitleaks` job executes
- THEN the job MUST run a gitleaks binary scan over the available changed commit range
- AND the job MUST NOT run the full-repository pre-commit gitleaks `--all-files` scan

#### Scenario: scheduled hosted CI keeps full-repository secret coverage

- GIVEN a hosted GitHub Actions or GitLab pipeline runs from the schedule trigger
- WHEN the `gitleaks` job executes
- THEN the job MUST run the full-repository pre-commit gitleaks `--all-files` scan
- AND the job MUST keep the gitleaks binary JSON report path available for artifacts

### Requirement: Gitleaks False-Positive Policy Uses Stable Configuration

Stable secret-scan false-positive policy MUST live in a shared gitleaks configuration instead of
line-sensitive commit fingerprints when the false positive is tied to a generated schema surface.

#### Scenario: policy registry schema keys are allowlisted by path and line pattern

- GIVEN policy registry JSON or TOML files contain schema metadata fields named `key`
- WHEN pre-commit, hosted CI, or the repo-local gitleaks wrapper runs gitleaks
- THEN the run MUST load `.gitleaks.toml`
- AND policy-registry `key = "policy.*"` metadata MUST be treated as an approved false positive
- AND `.gitleaksignore` MUST remain reserved for exceptional fingerprint suppressions

#### Scenario: schema-normalization key parameters are allowlisted by path and line pattern

- GIVEN schema-normalization Python helpers accept a parameter named `key`
- WHEN the repo-local gitleaks wrapper scans the working tree without git history
- THEN the run MUST load `.gitleaks.toml`
- AND `key: str` helper signatures in the schema-normalization owner MUST be treated as approved
  false positives
