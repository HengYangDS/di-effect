# Delta for change-lifecycle

---

## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state.

#### Scenario: official archive runs live-spec retention guard after success

- GIVEN `di-effect repo openspec official archive <slug> --yes` reports upstream success
- WHEN the repository wrapper completes the archive invocation
- THEN it MUST run `di-effect repo openspec check live-spec-diff`
- AND the wrapper MUST fail when that guard reports accidental live scenario deletion
- AND the wrapper MUST preserve the official archive output before reporting guard failure
