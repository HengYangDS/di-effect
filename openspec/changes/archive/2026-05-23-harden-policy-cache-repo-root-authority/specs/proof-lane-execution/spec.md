## MODIFIED Requirements

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted policy relative cache paths use declared repo root

- GIVEN a hosted policy job declares `DI_EFFECT_REPO_ROOT`
- AND a policy preflight probe resolves a relative cache path from an override or default
- WHEN the caller root is inside the declared repository root and the two roots differ
- THEN the relative cache path MUST resolve against `DI_EFFECT_REPO_ROOT`
- AND cache diagnostics MUST display the path relative to that same declared repository root
