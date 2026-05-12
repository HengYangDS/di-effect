# Delta for repo-ontology-governance

---

## ADDED Requirements

### Requirement: RepoOS Checks Do Not Require Ignored Runtime State In Fresh CI

RepoOS generated projection checks MUST validate tracked generated projections without requiring
ignored runtime-state artifacts under `var/` to already exist in fresh CI checkouts.

#### Scenario: default runtime JSON is absent in clean CI

- GIVEN a fresh CI checkout does not contain `var/artifacts/repo/repo_ontology.json`
- WHEN `di-effect repo ontology generate --check` evaluates default RepoOS outputs
- THEN the check MUST NOT fail solely because the ignored runtime JSON is absent
- AND it MUST still validate the tracked generated markdown projection

#### Scenario: generation still writes runtime state

- GIVEN an operator runs `di-effect repo ontology generate`
- WHEN RepoOS projections are materialized
- THEN the command MUST continue writing `var/artifacts/repo/repo_ontology.json`
- AND it MUST continue writing the tracked generated markdown projection
