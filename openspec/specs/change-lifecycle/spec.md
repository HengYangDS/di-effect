# Change Lifecycle Specification

---

## Purpose

OpenSpec change lifecycle semantics: when a change is required, where active work lives, how tasks
stay change-local, and when archive becomes authoritative.

---

## Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec
change folder before implementation begins, accepted current truth MUST remain under
[`openspec/specs/`](../) `<capability>/spec.md`, and repo-local closeout MUST verify that active
change state actually transitioned to canonical archive state. Repo-local archive closeout MUST also
normalize repository-owned Markdown hygiene, archived task state, and archive directory identity for
newly generated archive artifacts before downstream post-archive guards run. Task-branch replay MUST
normalize replayed archive directory identity before promoting integration results back to the
primary branch.

#### Scenario: Task status remains synchronized until archive

- GIVEN a change folder under [`openspec/changes/`](../../changes/README.md) `<slug>/`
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
- AND a canonical archive directory MUST exist under
  [`openspec/changes/archive/`](../../changes/archive/)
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

### Requirement: Archive Closeout Preserves Archived Markdown Link Validity

Repo-local OpenSpec archive closeout MUST preserve valid repo-relative Markdown links after an
active change moves into the canonical archive path, and change artifacts MUST avoid dead Markdown
links for non-tracked local or runtime paths.

#### Scenario: change artifacts render non-tracked local and runtime paths as literals

- GIVEN an active or archived change artifact mentions a local-only `.ai/...` path or a runtime
  artifact path under `var/`
- AND the repository does not track a live target at that location
- WHEN maintainers clean up documentation debt in that artifact
- THEN the path MUST be rendered as a literal code reference instead of a Markdown link
- AND tracked repository targets MUST keep valid repo-relative Markdown links

#### Scenario: nested change specs keep tracked repo-root links valid

- GIVEN an active change spec under `openspec/changes/<slug>/specs/<capability>/spec.md`
- WHEN that spec links to a tracked repo-root file
- THEN the relative path MUST resolve from the nested spec location during doc-link validation

### Requirement: Extract Topology Moves Require Design Evidence

Active changes that declare `reuse=extract` MUST include `design.md` before repo-local completeness
validation passes.

#### Scenario: extract transition without design fails completeness

- GIVEN an active change proposal declares `reuse=extract` for a capability bullet
- WHEN repo-local completeness validation evaluates the change folder
- THEN `design.md` MUST exist in that change folder
- AND completeness validation MUST fail when `design.md` is missing

### Requirement: Program-Level Kernel Convergence Changes Stay Slice-Bound

Oversized cross-package kernel convergence work MUST bind to one active program-level change and
MUST close through semantically detached slices rather than one mixed mega-batch.

#### Scenario: program-level change binds oversized convergence work

- GIVEN a worktree carries architecture, runtime, package, docs, and proof-surface edits that exceed
  one narrow change
- WHEN maintainers continue implementation on that branch
- THEN the branch MUST declare one active program-level change that explains the broader convergence
  program
- AND the branch MUST NOT rely only on unrelated narrow active changes to justify the wider scope

#### Scenario: detached closeout batch stays semantic and proofable

- GIVEN a program-level kernel convergence branch contains multiple semantic slices
- WHEN maintainers prepare one closeout batch
- THEN the selected batch MUST map to one dominant semantic center
- AND it MUST have one explicit proof closure
- AND unrelated remaining slices MUST stay out of that batch

### Requirement: Task Closeout Active Change Review Is Branch Scoped

Task closeout audit MUST base active OpenSpec change review on active change directories changed by
the task branch, not on every active change directory present in the worktree.

#### Scenario: primary-owned active changes do not block a task closeout review

- GIVEN the primary branch already contains multiple active OpenSpec change directories
- AND a task branch does not change those active change directories
- WHEN task closeout audit evaluates the task branch
- THEN the task branch MUST NOT receive `multiple_active_changes` solely because those primary-owned
  active changes are visible in the worktree

#### Scenario: root workflow docs do not count as active changes

- GIVEN a task branch changes direct workflow documents under `openspec/changes/`
- AND it does not change more than one active change directory
- WHEN task closeout audit evaluates the task branch
- THEN the task branch MUST NOT receive `multiple_active_changes` solely because those root workflow
  documents are under `openspec/changes/`

### Requirement: Repository Residue Policy Rejects Git Stash Entries

The backup/residual artifact gate MUST report existing git stash entries as repository residue, and
task-worktree retirement guidance MUST NOT present stash as a clean retirement path.

#### Scenario: stash entries are visible residue

- GIVEN the repository has one or more git stash entries
- WHEN the backup/residual artifact gate collects root issues
- THEN each stash entry MUST be reported as git stash residue
- AND task-worktree retirement guidance for dirty worktrees MUST require committing or handing off
  changes before retirement

### Requirement: Archive Live Spec Scope Guard

The repository archive closeout path MUST reject live OpenSpec spec edits that do not have a
matching changed delta spec for the same capability, except when the live spec change is limited to
Markdown link destination metadata, reference-definition metadata, or wrapping that leaves rendered
requirement prose unchanged.

#### Scenario: archive guard rejects unrelated live capability edits

- GIVEN a checkout changes `openspec/specs/<capability>/spec.md`
- AND no changed delta spec exists at `openspec/changes/**/specs/<capability>/spec.md`
- WHEN `di-effect repo openspec check live-spec-diff` runs
- THEN the command MUST fail
- AND the failure MUST identify the changed live spec path and missing matching delta scope

#### Scenario: archive guard accepts same-capability delta scope

- GIVEN a checkout changes `openspec/specs/<capability>/spec.md`
- AND a changed delta spec exists at `openspec/changes/**/specs/<capability>/spec.md`
- WHEN `di-effect repo openspec check live-spec-diff` runs
- THEN the command MUST accept the live spec change as scoped to the OpenSpec lifecycle change

#### Scenario: archive guard accepts rendered-prose-equivalent link metadata cleanup

- GIVEN a checkout changes `openspec/specs/<capability>/spec.md`
- AND the change only renames Markdown reference keys, updates link destination metadata, updates
  reference-definition rows, or rewraps prose without changing visible requirement text
- AND no changed delta spec exists at `openspec/changes/**/specs/<capability>/spec.md`
- WHEN `di-effect repo openspec check live-spec-diff` runs
- THEN the command MUST accept the live spec change as document-lifecycle hygiene
- AND visible requirement, scenario, or acceptance text changes MUST still require a matching
  capability delta

### Requirement: Closure Validation Drift Closes Through Task Worktrees

Closure validation that discovers or produces tracked repository artifact drift MUST close that
drift through a linked `task/*` worktree, OpenSpec cycle when the batch phase is OpenSpec-governed,
local commit, and `di-effect repo task-branch closeout`, while the primary checkout remains the
coordination root on `dev`.

#### Scenario: tracked closure validation drift opens a narrow task worktree

- GIVEN a closure validation sweep from the primary checkout reports tracked drift in DocOS
  artifacts, OpenSpec archive state, generated package metadata, decision artifacts, or another
  tracked generated surface
- WHEN fixing the drift requires modifying tracked files
- THEN maintainers or agents MUST restore the primary checkout to a clean coordination state
- AND they MUST perform the tracked fix in a linked `task/*` worktree with a narrow subject
- AND they MUST close the task through local closeout rather than committing directly on `dev`

#### Scenario: read-only closure validation does not require a new task

- GIVEN closure validation commands only read tracked files, inspect worktrees, or write ignored
  local reports under `var/`
- WHEN those commands do not modify tracked files
- THEN the validation MAY remain a read-only primary-checkout coordination activity
- AND no new task branch is required solely for the read-only audit

#### Scenario: unrelated worktrees remain out of scope

- GIVEN closure validation lists local task worktrees that were not created for the current batch
- WHEN the batch closes its own worktrees
- THEN unrelated worktrees MUST be reported as existing local state only
- AND the closure validation task MUST NOT delete, rebase, restore, or otherwise mutate those
  unrelated worktrees unless a separate governed task owns that cleanup
