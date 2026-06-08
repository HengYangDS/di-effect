# Change Lifecycle Delta: stable sweep identity cleanup

## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state. Repo-local archive closeout MUST also
normalize repository-owned Markdown hygiene and archived task state for newly generated archive
artifacts before downstream post-archive guards run.

#### Scenario: active change identities use stable version posture language

- GIVEN an active OpenSpec change describes dependency or tool version alignment
- WHEN maintainers name the change folder, proposal title, capability subject, or delta scenario
- THEN those identity surfaces MUST use stable semantic tokens
- AND they MUST NOT preserve unstable version-posture terms as active change identity
