## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state. Repo-local archive closeout MUST also
normalize repository-owned Markdown hygiene, archived task state, and archive directory identity for
newly generated archive artifacts before downstream post-archive guards run. Task-branch replay MUST
normalize replayed archive directory identity before promoting integration results back to the
primary branch.

#### Scenario: task-branch replay normalizes replayed archive directory identity

- GIVEN `di-effect repo task-branch closeout task/<task-id>` replays task commits through the
  dedicated integration worktree
- AND the replayed commits introduce an OpenSpec archive directory whose name includes an
  independent compact date segment in the slug portion after its `YYYY-MM-DD-` archive prefix
- WHEN the integration workflow prepares the result for primary fast-forward
- THEN it MUST rename the replayed archive directory before promoting the primary branch
- AND it MUST commit the bounded archive directory rename in the integration worktree
- AND the normalized archive directory slug MUST remove redundant compact date segments such as
  `YYYYMMDD`
- AND it MUST NOT remove semantic numeric tokens that are not standalone valid compact date segments
