# Delta for change-lifecycle

---

## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state.

#### Scenario: official archive preserves unrelated modified-requirement scenarios

- GIVEN a successful official archive applies a `## MODIFIED Requirements` delta to a live
  requirement that already has scenarios outside the delta
- AND the delta does not declare `## REMOVED Requirements` or `## RENAMED Requirements`
- WHEN the repository wrapper completes the archive invocation
- THEN pre-existing scenarios that are not named by the delta MUST remain in the live requirement
- AND `di-effect repo openspec check live-spec-diff` MUST still run after preservation
