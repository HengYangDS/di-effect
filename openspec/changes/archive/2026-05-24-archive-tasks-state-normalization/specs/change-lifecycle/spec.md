# Delta for change-lifecycle

---

## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state. Repo-local archive closeout MUST also
normalize repository-owned Markdown hygiene and archived task state for newly generated archive
artifacts before downstream post-archive guards run.

#### Scenario: official archive normalizes newly generated archive task state

- GIVEN `di-effect repo openspec official archive <slug> --yes` reports upstream success
- AND the official command creates a new directory under `openspec/changes/archive/`
- AND the new archive directory contains a `tasks.md` file with an existing `State` status line
- WHEN the repository wrapper completes the archive invocation
- THEN it MUST normalize that task state line to `State: archived` before running post-archive
  repo-local guards
- AND it MUST NOT synthesize missing `Status`, `Progress`, or checklist content
- AND it MUST NOT rewrite pre-existing archive directories as part of that archive invocation
