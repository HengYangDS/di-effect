# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Provider-Discovered Project Documents Live At Repository Root

Repository-provider project documents MUST keep provider-discovered entrypoint files at the
repository root while DocOS registry and generated docs projections remain scoped to governed
documents under `docs/`.

#### Scenario: GitLab project documents use root convention files

- GIVEN the repository exposes project overview, license, CI/CD, release history, and contribution
  guidance to GitLab
- WHEN project-surface files are inspected
- THEN the canonical files MUST be `README.md`, `LICENSE`, `.gitlab-ci.yml`, `CHANGELOG.md`, and
  `CONTRIBUTING.md` at repository root
- AND `docs/` MUST NOT retain duplicate changelog or contribution-guide documents for those same
  subjects

#### Scenario: DocOS registry excludes superseded project-surface duplicates

- GIVEN `CHANGELOG.md` and `CONTRIBUTING.md` are root project surfaces
- WHEN DocOS registry, catalog, and toctree artifacts are regenerated
- THEN old docs paths such as `docs/operations/release/CHANGELOG.md` and
  `docs/onboarding/contributing.md` MUST NOT remain registered or generated
- AND release notes under `docs/operations/release/` MAY remain governed docs

#### Scenario: GitLab Wiki remains a navigation projection

- GIVEN GitLab Wiki content is maintained for project navigation
- WHEN Wiki content references repository guidance
- THEN it MUST point back to tracked root project surfaces and the docs index
- AND it MUST NOT become a second canonical source for contribution, release, license, README, or
  CI/CD truth
