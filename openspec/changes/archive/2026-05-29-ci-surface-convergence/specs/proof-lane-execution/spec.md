## MODIFIED Requirements

### Requirement: Hosted GitLab Arm64 Proof Lanes Bootstrap Repo-Local Tooling

Hosted GitLab proof lanes that run on clean arm64 Linux runners MUST bootstrap the repo-local
tooling they depend on through tracked repository surfaces instead of assuming preinstalled x64
assets or preexisting global binaries.

#### Scenario: generated GitLab pipeline preserves the tracked arm64 bootstrap contract

- GIVEN `.config/ci/templates/hosted/gitlab-ci.yml` changes hosted arm64 proof bootstrap commands
- WHEN the generated `.gitlab-ci.yml` is refreshed from the tracked template
- THEN the generated pipeline MUST preserve the same repo-local bootstrap contract for the hosted
  proof lanes
- AND hosted proof execution MUST remain reproducible from repository state alone
