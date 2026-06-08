## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
`openspec/specs/` `<capability>/spec.md`, and repo-local closeout MUST verify that active change
state actually transitioned to canonical archive state. Repo-local archive closeout MUST also
normalize repository-owned Markdown hygiene, archived task state, and archive directory identity for
newly generated archive artifacts before downstream post-archive guards run. Task-branch replay MUST
normalize replayed archive directory identity before promoting integration results back to the
primary branch.

#### Scenario: Task status remains synchronized until archive

- GIVEN a change folder under `openspec/changes/` `<slug>/`
- WHEN repo-local completeness validation evaluates `tasks.md`
- THEN `State` and `Progress` status lines MUST be present
- AND `Progress` MUST match the checked and total checklist counts
- AND active changes MUST NOT declare `State: archived`

#### Scenario: Completed active tasks direct the contributor to archive

- GIVEN an active change whose `tasks.md` checklist is fully checked
- WHEN repo-local completeness validation runs
- THEN the change MUST fail completeness validation
- AND the failure MUST direct the contributor to
  `di-effect repo openspec official archive <slug> --yes`

#### Scenario: Repo-local archive closeout verifies canonical archive state

- GIVEN official `openspec archive <slug>` reports success
- WHEN repo-local archive closeout validation runs after official archive
- THEN the active change directory MUST no longer exist
- AND a canonical archive directory MUST exist under `openspec/changes/archive/`
- AND archived `tasks.md` MUST declare `State: archived` and complete progress before closeout
  succeeds

#### Scenario: Spec patch drift stops archive closeout before state verification

- GIVEN official archive output reports spec header drift and no state change
- WHEN repo-local archive closeout validation classifies that result
- THEN it MUST fail before repo-local cleanup runs
- AND it MUST suggest `--skip-specs` only when live specs are already synchronized elsewhere

#### Scenario: Fileless active change shells are residue, not active lifecycle state

- GIVEN the current checkout contains `openspec/changes/<slug>/` directories with no files
- WHEN maintainers inspect lifecycle state or run repo-local cleanup
- THEN those directories MUST be treated as workspace residue rather than canonical active change
  state
- AND repo-local cleanup MAY remove only the fileless shell directories
- AND file-backed active changes MUST remain untouched

#### Scenario: Archived task state is validated after archive

- GIVEN a change directory exists under `openspec/changes/archive/`
- WHEN `di-effect repo openspec archive-layout --check` evaluates that archive
- THEN the archived `tasks.md` MUST declare `State: archived`
- AND it MUST include complete `Progress` that matches checked and total checklist counts
- AND deferred downstream work MUST NOT appear as unchecked archived checklist items

#### Scenario: official archive runs live-spec scope and scenario guard after success

- GIVEN `di-effect repo openspec official archive <slug> --yes` reports upstream success
- WHEN the repository wrapper completes the archive invocation
- THEN it MUST run `di-effect repo openspec check live-spec-diff`
- AND the wrapper MUST fail when that guard reports out-of-scope live spec edits or accidental live
  scenario deletion
- AND the wrapper MUST preserve the official archive output before reporting guard failure

#### Scenario: official archive preserves unrelated modified-requirement scenarios

- GIVEN a successful official archive applies a `## MODIFIED Requirements` delta to a live
  requirement that already has scenarios outside the delta
- AND the delta does not declare `## REMOVED Requirements` or `## RENAMED Requirements`
- WHEN the repository wrapper completes the archive invocation
- THEN pre-existing scenarios that are not named by the delta MUST remain in the live requirement
- AND `di-effect repo openspec check live-spec-diff` MUST still run after preservation

#### Scenario: official archive normalizes newly generated archive Markdown

- GIVEN `di-effect repo openspec official archive <slug> --yes` reports upstream success
- AND the official command creates a new directory under `openspec/changes/archive/`
- WHEN the repository wrapper completes the archive invocation
- THEN it MUST normalize Markdown line breaks inside the newly created archive directory before
  running post-archive repo-local guards
- AND it MUST NOT rewrite pre-existing archive directories as part of that archive invocation

#### Scenario: official archive normalizes newly generated archive task state

- GIVEN `di-effect repo openspec official archive <slug> --yes` reports upstream success
- AND the official command creates a new directory under `openspec/changes/archive/`
- AND the new archive directory contains a `tasks.md` file with an existing `State` status line
- WHEN the repository wrapper completes the archive invocation
- THEN it MUST normalize that task state line to `State: archived` before running post-archive
  repo-local guards
- AND it MUST NOT synthesize missing `Status`, `Progress`, or checklist content
- AND it MUST NOT rewrite pre-existing archive directories as part of that archive invocation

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

#### Scenario: active change identities use stable version posture language

- GIVEN an active OpenSpec change describes dependency or tool version alignment
- WHEN maintainers name the change folder, proposal title, capability subject, or delta scenario
- THEN those identity surfaces MUST use stable semantic tokens
- AND they MUST NOT preserve unstable version-posture terms as active change identity
