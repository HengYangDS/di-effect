# Delta for control-plane-coordination

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Task And Integration Worktree Bootstrap Reuse Shared Path And Upstream Helpers

Task and integration worktree bootstrap surfaces MUST centralize linked-worktree target-path
conflict detection, explicit branch upstream resolution, and accidental integration-upstream
clearing through one shared helper layer so local-first coordination semantics stay aligned.

#### Scenario: explicit branch callers reuse the shared upstream resolver

- GIVEN one task, integration, or archive helper needs the upstream name for a specific local branch
- WHEN it calls the shared upstream resolver with that explicit branch name
- THEN the resolver MUST inspect the named branch instead of the current HEAD branch
- AND it MUST return one stable string result that downstream bootstrap or archive flows can
  consume without `None` special cases

#### Scenario: local archive helpers avoid private Windows path dependencies

- GIVEN one task archive or shelf-recovery flow needs Windows long-path normalization
- WHEN the helper prepares local archive filesystem operations
- THEN it MUST use a public or local helper surface owned by the same module boundary
- AND it MUST NOT import private path helpers from unrelated packages just to reach Windows
  long-path behavior
