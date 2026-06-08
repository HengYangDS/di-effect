# change-lifecycle Delta

## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state. Repo-local archive closeout MUST also
normalize repository-owned Markdown hygiene, archived task state, and archive directory identity for
newly generated archive artifacts before downstream post-archive guards run.

#### Scenario: archive-layout apply normalizes historical duplicate compact date directories

- GIVEN existing OpenSpec archive directories repeat a compact date segment in the slug portion
  after the canonical `YYYY-MM-DD-` prefix
- WHEN `di-effect repo openspec archive-layout --apply` runs
- THEN it MUST rename those directories through the canonical archive directory identity helper
- AND it MUST keep the canonical `YYYY-MM-DD-` archive prefix
- AND it MUST leave conflicting target paths unresolved instead of overwriting existing archive
  directories
- AND `di-effect repo openspec archive-layout --check` MUST remain the validation authority after
  apply completes
