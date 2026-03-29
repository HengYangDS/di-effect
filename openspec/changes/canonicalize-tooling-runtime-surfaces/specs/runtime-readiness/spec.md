# Runtime Readiness Specification Delta

---

## ADDED Requirements

### Requirement: Canonical Runtime Readiness Helpers Are Shared Across Host And Container Flows

Docker autonomy runtime readiness and GitLab validation backend readiness MUST reuse shared
package-owned runtime helpers so host and container entrypoints observe the same readiness contract.

#### Scenario: Docker autonomy runtime actions share one readiness surface

- GIVEN `scripts.maintenance.manage_autonomy_runtime` runs a status, doctor, start, stop, or
  recover action
- WHEN it evaluates Docker runtime state
- THEN it MUST delegate to shared package-owned Docker runtime helpers
- AND readiness, service-status, and CI-toolchain probe semantics MUST come from those canonical
  helpers rather than script-local copies

#### Scenario: GitLab validation entrypoints share backend readiness checks

- GIVEN GitLab validation or CI emulation entrypoints need backend availability or command
  resolution
- WHEN they evaluate `glab` or `gitlab-ci-local` readiness
- THEN they MUST reuse the canonical package-owned GitLab validation runtime helpers
- AND host and container entrypoints MUST keep one backend-selection contract
