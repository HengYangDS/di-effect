# Delta for change-lifecycle

---

## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state.

#### Scenario: Archived task state is validated after archive

- GIVEN a change directory exists under `openspec/changes/archive/`
- WHEN `di-effect repo openspec archive-layout --check` evaluates that archive
- THEN the archived `tasks.md` MUST declare `State: archived`
- AND it MUST include complete `Progress` that matches checked and total checklist counts
- AND deferred downstream work MUST NOT appear as unchecked archived checklist items
