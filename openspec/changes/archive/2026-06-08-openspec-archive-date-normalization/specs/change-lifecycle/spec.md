## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state. Repo-local archive closeout MUST also
normalize repository-owned Markdown hygiene, archived task state, and archive directory identity for
newly generated archive artifacts before downstream post-archive guards run.

#### Scenario: official archive normalizes newly generated archive directory identity

- GIVEN `di-effect repo openspec official archive <slug> --yes` reports upstream success
- AND the official command creates a new directory under `openspec/changes/archive/`
- AND the new archive directory name includes an independent compact date segment in the slug
  portion after its `YYYY-MM-DD-` archive prefix
- WHEN the repository wrapper completes the archive invocation
- THEN it MUST rename that newly created archive directory before running post-archive repo-local
  guards
- AND the normalized archive directory name MUST keep the `YYYY-MM-DD-` archive prefix
- AND the normalized archive directory slug MUST remove redundant compact date segments such as
  `YYYYMMDD`
- AND it MUST NOT rewrite pre-existing archive directories as part of that archive invocation

#### Scenario: archive-layout rejects duplicate compact date slug segments

- GIVEN a change directory exists under `openspec/changes/archive/`
- AND its directory name starts with the canonical `YYYY-MM-DD-` archive prefix
- AND its slug portion contains an independent compact date segment such as `YYYYMMDD`
- WHEN `di-effect repo openspec archive-layout --check` evaluates that archive
- THEN the check MUST report the archive directory as noncanonical
- AND the report MUST include the normalized archive directory path without the redundant compact
  date segment
