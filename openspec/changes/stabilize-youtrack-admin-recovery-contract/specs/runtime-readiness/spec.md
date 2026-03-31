# Spec

---

## MODIFIED Requirements

### Requirement: Script entrypoints reuse the package-owned recovery implementation

YouTrack admin recovery MUST remain package-owned runtime logic that script entrypoints and runtime
manager flows can reuse directly.

#### Scenario: package recovery module avoids script-only CLI runtime coupling

- GIVEN `di_effect_tooling.work_tracking.youtrack_admin_recovery` is imported by script or runtime
  entry surfaces
- WHEN repository policy or static quality gates validate that package module
- THEN the package module MUST NOT require script-only CLI runtime helpers for import or execution
- AND outer script surfaces MAY adapt CLI-specific output and argument handling around that package
  implementation
