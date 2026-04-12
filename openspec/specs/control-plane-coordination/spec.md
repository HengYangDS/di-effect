# Control Plane Coordination Specification

---

## Purpose

Multi-agent coordination state, claim isolation, and master-provider rules.

---

## Requirements

### Requirement: Single-Master Provider

The work-tracking control plane MUST enforce exactly one master provider at any time, and the
repo-local default/master pair MUST preserve pure-local execution by defaulting both values to
`control_plane`.

#### Scenario: local-first policy resolves control plane as the default master

- GIVEN the tracked repo work-tracking policy
- WHEN default-provider and single-master checks evaluate ordinary local execution
- THEN `provider` MUST resolve to `control_plane`
- AND `single_master` MUST resolve to `control_plane`
- AND the default path MUST NOT require GitLab or YouTrack readiness

#### Scenario: hosted trackers remain adapter-only unless policy changes

- GIVEN `youtrack` and `gitlab` are listed as adapter-only providers in the tracked policy
- WHEN those providers participate in sync or view operations
- THEN they MAY act as projection or operation adapters
- AND they MUST NOT become lifecycle authority unless the tracked policy is deliberately changed

### Requirement: Local-First Runtime Surfaces Report Mutation And Authority Planes

Local-first control-plane runtime surfaces MUST disclose when task mutation is happening under
`var/tools/agents/*` while executable authority is configured on another provider.

#### Scenario: doctor and status show split authority

- GIVEN work-tracking policy configures `youtrack` as the single-master provider
- AND `python -m di_effect_cli.agents.cli` is still mutating local control-plane state
- WHEN `doctor` or `status --json` renders the current runtime state
- THEN the output MUST include the local mutation plane
- AND it MUST include the configured authority plane
- AND it MUST say whether direct provider mutation is active

#### Scenario: generated board warns when local mutation and authority diverge

- GIVEN generated board output is refreshed from the local control-plane runtime
- AND the configured authority plane differs from the local mutation plane
- WHEN the board is rendered
- THEN it MUST state that the CLI is mutating local runtime state
- AND it MUST identify the configured authority provider
- AND it MUST warn that task lifecycle, claim, release, and note events remain local for that
  entrypoint

### Requirement: Multi-Agent Shared State Isolation

Multi-agent coordination MUST maintain claim isolation when multiple agents operate concurrently on the shared control-plane state.

#### Scenario: Dual-agent parallel claim and release

- GIVEN two agents with distinct AGENT_ID values
- WHEN both agents claim different tasks concurrently
- THEN the board MUST render each agent's claim independently
- AND releasing one agent's claim MUST NOT affect the other agent's claim

### Requirement: Task Contracts Use One `responsible_agent_id`

The control-plane MUST encode task-contract accountability with `responsible_agent_id`.
This field is distinct from transient claim holders and from `shared_file_owner_task_id`.
The live task-contract field MUST NOT use the ambiguous bare key `owner`.

#### Scenario: task contract keeps accountable agent separate from claim state

- GIVEN task intake records contract fields for one task
- WHEN the control-plane persists or projects task accountability
- THEN it MUST store the accountable agent under `responsible_agent_id`
- AND active claim state MUST remain separate from that task-contract field
- AND `shared_file_owner_task_id` MUST remain separate from both concepts

### Requirement: Shared Files Require One `shared_file_owner_task_id`

The control-plane MUST treat overlapping task files as blocked by default.
An overlapping file becomes intentionally shareable only when every participating task declares the
file in `shared_files` and every declaration resolves to one `shared_file_owner_task_id`.
Only the task named by `shared_file_owner_task_id` may commit that shared file.

#### Scenario: task named by `shared_file_owner_task_id` may commit an intentionally shared file

- GIVEN task `task-a` and task `task-b` both include [`pyproject.toml`](../../../pyproject.toml)
  in `task.files`
- AND both tasks declare [`pyproject.toml`](../../../pyproject.toml) in `shared_files`
- AND both tasks declare `shared_file_owner_task_id=task-a`
- WHEN `task-a` plans a commit that includes [`pyproject.toml`](../../../pyproject.toml)
- THEN the commit plan MUST allow the shared file
- AND the shared file MUST remain visible as owned shared overlap in diagnostics

#### Scenario: task outside `shared_file_owner_task_id` is rejected for a shared file

- GIVEN task `task-a` and task `task-b` both include [`pyproject.toml`](../../../pyproject.toml)
  in `task.files`
- AND both tasks declare [`pyproject.toml`](../../../pyproject.toml) in `shared_files`
- AND both tasks declare `shared_file_owner_task_id=task-a`
- WHEN `task-b` plans a commit that includes [`pyproject.toml`](../../../pyproject.toml)
- THEN the control-plane MUST reject the commit plan
- AND the rejection MUST state that only the task named by `shared_file_owner_task_id` may commit the shared file

#### Scenario: shared declaration without one `shared_file_owner_task_id` is invalid

- GIVEN overlapping tasks declare the same file as shared
- AND the overlapping tasks do not resolve to exactly one task id through `shared_file_owner_task_id`
- WHEN diagnostics or commit planning analyze the overlap
- THEN the overlap MUST be reported as invalid shared ownership
- AND commits touching that file MUST be rejected until ownership is fixed

### Requirement: Primary Checkout Remains Canonical Integration Root

The repository primary checkout MUST stay on the canonical integration branch, MUST treat
`integration/dev` as a local proof lane, and MUST separate remote candidate publication from
accepted integration history.

#### Scenario: repeated local integration replays only pending task commits

- GIVEN a finished `task/example-fix` branch was already replayed into local `dev` through the
  dedicated integration worktree
- AND the task branch later receives one additional linear follow-up commit such as OpenSpec
  closeout
- WHEN the operator runs the tracked local integration command again for that same task branch
- THEN the runtime MUST skip task commits whose patches are already present in the target
  integration branch
- AND it MUST replay only commits that still carry unlanded patch content

### Requirement: Hidden IDE Work State Must Surface Explicitly

Hidden IDE-local work buffers MUST NOT remain as repo-root hidden state because they bypass task
worktree visibility, branch isolation, and durable coordination.

#### Scenario: JetBrains shelf blocks coordination until surfaced

- GIVEN JetBrains writes shelved patches under `.idea/shelf`
- WHEN root artifact hygiene or coordination guardrails run
- THEN the repository MUST fail closed on `.idea/shelf`
- AND remediation MUST direct the operator to recover the shelved change into the correct task
  worktree before deletion
- AND generic cleanup MUST NOT auto-delete `.idea/shelf` before that recovery step

#### Scenario: explicit shelf recovery archives hidden IDE state before source cleanup

- GIVEN `.idea/shelf` exists in the affected checkout
- WHEN `python -m scripts.git.recover_ide_shelf --drop-source --repair-primary` runs from that
  checkout
- THEN the runtime MUST archive the full source shelf tree under `var/artifacts/handoffs/ide_shelf/`
- AND it MUST apply recovered patch payloads into an explicit task worktree
- AND it MUST delete `.idea/shelf` only after the archive and patch apply steps succeed
- AND it MUST repair the primary checkout back to `dev` only after the source checkout is clean

### Requirement: Worktree Residue Audit Classifies Cleanup Candidates Conservatively

Repository-local worktree residue audits MUST classify repo-named sibling directories and temp
residue conservatively so protected worktrees stay visible, review-only candidates are not deleted
implicitly, and only low-risk temp leftovers surface as `safe_to_delete`.

#### Scenario: registered worktrees stay protected in the audit report

- GIVEN the repository has registered worktrees from `git worktree list --porcelain`
- WHEN `python -m scripts.maintenance.audit_worktree_residue` runs
- THEN each registered worktree path MUST appear as `protected`
- AND the audit MUST include the linked branch name when that metadata is available

#### Scenario: unregistered git sibling directories stay review-only

- GIVEN a repo-named sibling directory contains `.git`
- AND that path is absent from the registered worktree set
- WHEN `python -m scripts.maintenance.audit_worktree_residue` runs
- THEN the audit MUST classify that directory as `review`
- AND it MUST NOT classify that directory as `safe_to_delete`

#### Scenario: stale temp residue becomes safe only without process references

- GIVEN a repo-named temp directory is not a git checkout
- AND it is empty or older than the configured stale-age threshold
- WHEN `python -m scripts.maintenance.audit_worktree_residue` runs
- THEN the audit MAY classify that directory as `safe_to_delete`
- BUT only when no running process command line references that path

### Requirement: Task Contracts Persist Branch, Dependencies, And Context Refs

Task contracts MUST persist stable `task_branch`, `depends_on_task_ids`, and `context_refs`
values so parallel work stays durable across chats and worktrees.

#### Scenario: omitted task branch normalizes to the task convention

- GIVEN a task is added or updated without an explicit branch
- WHEN the control-plane persists or projects the task contract
- THEN it MUST normalize the branch to `task/<task-id>`

#### Scenario: unresolved dependencies block projection and selection

- GIVEN task `task-b` declares `depends_on_task_ids=[task-a]`
- AND `task-a` is not complete
- WHEN projection, diagnostics, or focus scoring evaluates `task-b`
- THEN `task-b` MUST project to `blocked`
- AND it MUST NOT be recommended as the next runnable task

#### Scenario: context refs remain visible across chats

- GIVEN a task declares one or more `context_refs`
- WHEN board or status surfaces render that task
- THEN they MUST show the persisted refs
- AND the workflow MUST NOT rely on chat-local memory as the only context source

### Requirement: Claims Bind Tasks To One Checkout

Claims MUST record durable checkout metadata and MUST reject reuse from a different checkout.

#### Scenario: claim records durable checkout metadata

- GIVEN an agent claims a task from a linked task worktree on the correct task branch
- WHEN the claim lease is written
- THEN it MUST persist `checkout_root`, `checkout_branch`, `checkout_kind`, `primary_root`,
  `primary_expected_branch`, and `expected_checkout_root`

#### Scenario: primary-checkout claim entry bootstraps the canonical task worktree

- GIVEN an operator is in the primary checkout on the expected integration branch
- WHEN they invoke a claim-capable control-plane entry surface with task-worktree bootstrap enabled
- THEN the control-plane MUST create or reuse the canonical linked task worktree for that task
  branch
- AND it MUST re-run claim binding from that linked worktree instead of writing a
  primary-checkout claim
- AND the resulting claim lease MUST record the linked worktree path as `checkout_root`

#### Scenario: direct primary-checkout claim binding remains invalid without bootstrap

- GIVEN an operator is in the primary checkout
- WHEN claim binding runs without task-worktree bootstrap
- THEN the control-plane MUST reject the claim
- AND it MUST direct the operator to the canonical task worktree path

#### Scenario: commit cannot reuse a claim from another checkout

- GIVEN a task claim was recorded from checkout `A`
- WHEN commit planning or execution runs from checkout `B`
- THEN the control-plane MUST reject the workflow
- AND it MUST require the claim to be refreshed or released first

### Requirement: Durable Task Handoffs Preserve Cross-Chat Context

Task handoffs MUST persist durable capsules so a new chat can resume work without relying on
conversation history alone.

#### Scenario: task handoff writes durable capsule and task metadata

- GIVEN a claimed task has a completed step, a next action, and optional evidence or spec refs
- WHEN `task handoff` runs
- THEN the control-plane MUST write markdown and JSON handoff artifacts under the shared runtime
  state root
- AND task state MUST record the handoff reference, next action, and updated timestamp

### Requirement: Shared-Worktree Branch Switching Preserves Foreign Claims

Automatic task-branch checkout MUST be allowed only inside non-primary linked worktrees and only
when no foreign active claim shares that checkout.

#### Scenario: foreign active claim in the same checkout blocks automatic checkout

- GIVEN the current linked worktree branch is not the target task branch
- AND a foreign agent holds another active non-stale claim in the same checkout
- WHEN commit planning or execution attempts automatic branch checkout
- THEN the control-plane MUST reject the branch switch
- AND the rejection MUST direct the operator to `branch_strategy=none` or isolated worktrees

#### Scenario: foreign active claim in a different checkout does not block automatic checkout

- GIVEN the current linked worktree branch is not the target task branch
- AND foreign active claims exist only in other checkout roots
- WHEN commit planning or execution uses `branch_strategy=task`
- THEN the control-plane MAY switch to the target task branch
- AND foreign claims from other checkout roots MUST NOT block that switch

### Requirement: Push Coordination Defers Rather Than Herds

Push automation MUST support pacing so many agents do not immediately stack expensive push
operations on one shared repository.

#### Scenario: recent foreign push defers a new push attempt

- GIVEN task `task-a` is ready to commit with `push=true`
- AND a different task from another agent pushed recently within the configured cooldown window
- WHEN `task-a` executes the commit workflow
- THEN the commit MUST still succeed
- AND the push attempt MUST be deferred rather than failed
- AND the workflow MUST surface the cooldown reason in machine-readable output or the human plan

### Requirement: Task Commit Cadence Is Observable From Event History

Task rhythm MUST be observable without inventing a second task-state ledger.

#### Scenario: cadence drift is reported from commit notes

- GIVEN a claimed task declares `commit_cadence_minutes`
- AND the task has no recent commit note within that cadence window
- WHEN diagnostics analyze the control-plane state
- THEN diagnostics MUST warn that the task missed commit cadence
- AND diagnostics MUST suggest restoring commit rhythm for that task

### Requirement: Shared-Worktree Collaboration Profiles Preserve Guardrail Wiring

Tracked collaboration git profiles that participate in shared-worktree commit flow MUST keep the
universal-gate pre-commit entrypoint and shared-worktree safety guardrails in the tracked files.

#### Scenario: interactive and unattended profiles prepend explicit universal gate execution

- GIVEN the tracked interactive and unattended collaboration git profiles
- WHEN the repository validates their contract
- THEN [`.config/tooling/agents/profiles/interactive.toml`](../../../.config/tooling/agents/profiles/interactive.toml)
  MUST prepend
  `python -m scripts.run.run_universal_gate --stage commit --execute --source agent_profile_interactive`
  in `pre_commit_commands`
- AND [`.config/tooling/agents/profiles/unattended.toml`](../../../.config/tooling/agents/profiles/unattended.toml)
  MUST prepend
  `python -m scripts.run.run_universal_gate --stage commit --execute --source agent_profile_unattended`
  in `pre_commit_commands`

#### Scenario: unattended profile stays aligned with unattended git policy semantics

- GIVEN [`.config/tooling/agents/git.unattended.toml`](../../../.config/tooling/agents/git.unattended.toml)
- AND [`.config/tooling/agents/profiles/unattended.toml`](../../../.config/tooling/agents/profiles/unattended.toml)
- WHEN the repository validates their shared-worktree safety contract
- THEN the tracked unattended profile MUST preserve the same values for
  `branch_strategy`, `auto_include_unrelated`, `auto_include_untracked`, `auto_commit`, `auto_push`,
  `protect_shared_worktree_branch_switch`, and `push_cooldown_seconds`
- AND [`.config/tooling/agents/git.toml`](../../../.config/tooling/agents/git.toml),
  [`.config/tooling/agents/git.unattended.toml`](../../../.config/tooling/agents/git.unattended.toml),
  [`.config/tooling/agents/profiles/interactive.toml`](../../../.config/tooling/agents/profiles/interactive.toml),
  and [`.config/tooling/agents/profiles/unattended.toml`](../../../.config/tooling/agents/profiles/unattended.toml)
  MUST keep `protect_shared_worktree_branch_switch = true`

### Requirement: Isolated Worktree Control-Plane Commands Bind to the Current Checkout Root

Control-plane commands MUST resolve the current checkout root from the command working directory for
git operations and relative-path decisions, even if the loaded package came from another checkout.
Shared runtime state under `var/tools/agents/` MUST resolve under the primary checkout root so all
linked worktrees observe one board, claim, and handoff surface.

#### Scenario: linked worktree command preserves checkout identity and shared state root

- GIVEN an operator runs `python -m di_effect_cli.agents.cli ...` from a nested directory inside
  an isolated `git worktree`
- WHEN the control-plane resolves its paths
- THEN it MUST use the linked checkout as the current checkout root
- AND it MUST use the primary checkout as the shared `state_root`
- AND default board, claim, and handoff paths MUST live under `state_root/var/tools/agents/`

#### Scenario: non-checkout invocation falls back to the canonical installed root

- GIVEN the current working directory is not inside a recognizable repository checkout
- WHEN the control-plane resolves its checkout and state roots
- THEN it MAY fall back to the canonical installed-package checkout root
- AND that fallback MUST preserve existing non-checkout behavior

### Requirement: Task Worktree Bootstrap Preserves Primary IDE Separation

Task-worktree bootstrap MUST prune stale `prunable` worktree metadata before deciding whether a
canonical task worktree already exists or whether the target path is still reserved.

#### Scenario: bootstrap prunes stale worktree residue before reusing a task branch

- GIVEN a prior linked `task/example-fix` worktree directory is already gone
- AND `git worktree list --porcelain` still reports that branch as `prunable`
- WHEN another bootstrap request targets `task/example-fix`
- THEN the runtime MUST prune stale worktree metadata before active-branch binding checks
- AND it MUST allow canonical task-worktree reuse or recreation without manual Git metadata repair

### Requirement: Primary Checkout Stays Coordination-Only For Tracked Commits

The primary checkout MUST remain the shared coordination root on the integration branch and MUST
NOT be used to create tracked repository commits through ordinary commit, `cherry-pick`, merge
commit, or rebase-created commit entrypoints. Agent-facing tracked workflow instructions and thin
host adapters MUST redirect tracked repo changes into linked task worktrees before implementation
continues and MUST mirror the tracked branch-role contract for local versus remote publication.

#### Scenario: tracked entrypoints preserve local-only branch roles

- GIVEN tracked agent or host entrypoint guidance tells contributors how to perform tracked repo
  changes
- WHEN the local agent-guide contract is validated
- THEN those entrypoints MUST state that `task/*` and `integration/*` remain local-only branches
- AND they MUST identify `submit/*` as the only developer-publishable remote review branch
- AND they MUST direct remote review publication to
  `python -m scripts.git.export_submit_branch task/<task-id> --push`
- AND they MUST direct local closure to
  `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`

### Requirement: Local Branch Promotion Uses a Dedicated Integration Worktree

Local branch integration and release promotion MUST run through one dedicated linked integration
worktree so the primary checkout stays on the canonical integration branch and remains a
coordination-only root. Internal replay and fast-forward git plumbing for that promotion path MUST
isolate repository hook execution so local hook side effects cannot mutate the worktree during
integration itself. Local branch-publication guards, local audit surfaces for forbidden published
remote-tracking refs, and reviewed promotion checks for the tracked
`submit/* -> dev -> master` lifecycle MUST derive branch-role decisions from the same canonical
evaluator so local-first and hosted collaboration cannot drift.

#### Scenario: local audit surfaces forbidden published remote residue

- GIVEN locally tracked remote refs include published `task/example-fix` or `integration/dev`
- WHEN `python -m scripts.git.audit_forbidden_remote_branches` runs
- THEN the report MUST classify those refs as forbidden published remote branches
- AND it MUST recommend the canonical `git push <remote> --delete <branch>` cleanup command
- AND it MUST NOT require network access, fetch, prune, or remote mutation

#### Scenario: strict audit fails closed while preserving the report

- GIVEN the local audit finds at least one forbidden published remote branch
- WHEN `python -m scripts.git.audit_forbidden_remote_branches --strict` runs
- THEN the command MUST still write the machine-readable report
- AND it MUST return non-zero

### Requirement: Explicit Task Ref Archive Cleanup Preserves Recovery

The repository MUST provide one explicit local-first task-ref archive cleanup surface that preserves
recoverable history before optional local ref deletion.

#### Scenario: default archive roots stay unique across repeated local cleanup runs

- GIVEN an operator runs the default task-ref archive cleanup flow without an explicit archive root
- AND one earlier cleanup run in the same second already populated the default timestamped archive
  root under `preservation-<repo>`
- WHEN the next cleanup run starts
- THEN the runtime MUST allocate a distinct off-repo preservation batch root for the later run
- AND it MUST preserve the earlier archive payload instead of failing because the first batch root
  already exists

### Requirement: Local-First Authority Projection Uses One Explicit Dry-Run Surface

The local-first `agents` CLI MUST project task state into the configured authority only through one
explicit command surface that defaults to dry-run.

#### Scenario: project dry-run plans authority mutations without writing the provider

- GIVEN local runtime task state exists under `control_plane`
- WHEN an operator runs `python -m di_effect_cli.agents.cli project`
- THEN the command MUST load local runtime state and authority state
- AND it MUST write a report describing planned create, update, transition, or close-stale actions
- AND it MUST NOT mutate the authority provider

#### Scenario: project apply performs authority mutations explicitly

- GIVEN a valid authority provider is configured and ready
- WHEN an operator runs `python -m di_effect_cli.agents.cli project --apply`
- THEN the command MAY create, update, transition, or close authority tasks to match local runtime
- AND the command MUST persist a machine-readable projection report

#### Scenario: project is rejected when authority is local control plane

- GIVEN the configured authority plane is `control_plane`
- WHEN an operator runs `python -m di_effect_cli.agents.cli project`
- THEN the command MUST fail closed
- AND it MUST state that explicit provider projection is not required

### Requirement: Blocked Task States Require Explicit Reason

Local-first task creation and task status transitions MUST reject `blocked` when no explicit reason
is supplied.

#### Scenario: task add blocked without reason is rejected

- GIVEN an operator runs `task add` with `status=blocked`
- WHEN no reason is supplied
- THEN the control-plane MUST reject task creation
- AND it MUST instruct the operator to provide `--reason`

#### Scenario: task move blocked without reason is rejected

- GIVEN an existing task
- WHEN an operator runs `move` with `status=blocked` and no reason
- THEN the control-plane MUST reject the transition
- AND it MUST NOT append a `task.move` event

### Requirement: Claims Fail Closed On Unsafe Active Coordination

Claim acquisition MUST inspect active local coordination state before writing a lease.

#### Scenario: claim reusing a checkout with another active task is rejected

- GIVEN the current linked checkout root already has a foreign non-stale claim for another task
- WHEN an operator claims a different task from that same checkout
- THEN the control-plane MUST reject the claim
- AND the rejection MUST direct the operator to isolated linked task worktrees

#### Scenario: claim overlapping foreign active files without shared ownership is rejected

- GIVEN the target task overlaps files with a foreign active claimed task
- AND the overlapping files do not resolve through a valid shared-file ownership contract
- WHEN claim acquisition runs
- THEN the control-plane MUST reject the claim before writing the lease

#### Scenario: claim overlapping foreign active files with valid shared ownership is allowed

- GIVEN the target task overlaps files with a foreign active claimed task
- AND all overlapping files are declared in `shared_files`
- AND the overlapping tasks resolve to one `shared_file_owner_task_id`
- WHEN claim acquisition runs
- THEN the control-plane MAY write the claim lease
- AND diagnostics MUST continue to surface the overlap as intentional shared ownership

### Requirement: Local-First MCP Profiles Follow The Master Provider

Work-tracking defaults MUST align the default MCP profile with the local-first master provider so
ordinary local execution resolves the control-plane-facing profile without hosted tracker
assumptions.

#### Scenario: control-plane default profile resolves to `agentic-memory`

- GIVEN no explicit provider-specific MCP profile override
- WHEN work-tracking runtime policy resolves its default profile
- THEN the default MCP profile MUST be `agentic-memory`
- AND the `control_plane` provider mapping MUST also resolve to `agentic-memory`

#### Scenario: task-provider fallback follows the tracked local-first policy

- GIVEN no explicit task provider override at the task runtime boundary
- WHEN task provider resolution falls back to the tracked policy default
- THEN the fallback provider MUST resolve to `control_plane`
- AND the fallback path MUST NOT hard-code GitLab or any other hosted tracker

### Requirement: Guarded Task Worktree Retirement Preserves Local Recovery

The repository MUST provide one explicit local-first task-worktree retirement surface that removes
only clean landed linked task worktrees and archives the backing local `task/*` ref before
optional local ref deletion.

#### Scenario: retirement accepts patch-equivalent landed task branches

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND local `dev` already contains patch-equivalent copies of every remaining task branch commit
- WHEN the operator runs `python -m scripts.git.retire_task_worktree task/example-fix`
- THEN the runtime MUST treat the task branch as landed for cleanup
- AND it MUST allow worktree retirement and local ref archive cleanup to proceed

### Requirement: GitLab Branch Governance Baseline Is Tracked Locally

The repository MUST codify the expected GitLab branch-governance baseline for the tracked
collaboration path as a local contract so hosted branch administration stays aligned with the
branch-promotion model even when ordinary development runs without remote access.

#### Scenario: local contract stays aligned with branch-promotion roles

- GIVEN the repository tracks branch-promotion roles for `task/*`, `integration/*`, `submit/*`,
  integration branches, and release branches
- WHEN the local GitLab branch-governance contract is validated
- THEN the local-only execution and proof roles MUST remain non-publishable remote targets
- AND `submit/*` MUST remain the only developer-publishable remote review surface
- AND tracked integration and release branches MUST remain governed by maintainer merge authority
  and required merge-request approval

#### Scenario: contributor-facing admin baseline stays in sync with the tracked contract

- GIVEN contributor guidance publishes one GitLab admin baseline block
- WHEN the local GitLab branch-governance contract check runs
- THEN that published baseline block MUST match the tracked contract rendering
- AND drift between policy and contributor guidance MUST fail closed

#### Scenario: operator exports the admin checklist locally

- GIVEN the tracked GitLab branch-governance contract is available locally
- WHEN the operator runs the local export command with `--format markdown`
- THEN the command MUST emit one operator-facing Markdown checklist derived from the tracked
  contract only
- AND that checklist MUST preserve the same branch-role invariants documented in contributor
  guidance

#### Scenario: operator exports machine-readable admin data locally

- GIVEN the tracked GitLab branch-governance contract is available locally
- WHEN the operator runs the local export command with `--format json`
- THEN the command MUST emit machine-readable JSON derived from the same contract state
- AND the JSON export MUST stay semantically aligned with the Markdown checklist export

### Requirement: Task Closeout Audit Classifies Local Task Closure Backlog

Task-closeout audit MUST treat stale `prunable` Git worktree metadata as ref-only residue instead
of a live active task worktree.

#### Scenario: audit reports a landed prunable task worktree as ref-only residue

- GIVEN local `task/example-fix` still exists as a local task ref
- AND `git worktree list --porcelain` marks the former linked task checkout as `prunable`
- AND local `dev` already contains every remaining task patch
- WHEN `python -m scripts.git.audit_task_closeout` runs
- THEN the report MUST classify that branch from ref state rather than active worktree state
- AND it MUST keep the branch eligible for canonical local-first closeout
- AND the reason codes MUST surface the stale `prunable` metadata for reviewability

### Requirement: Explicit Task Closeout Reuses Local Integration And Cleanup Helpers

Mutating local-first task closeout MUST prune stale worktree metadata before deciding whether a
landed task branch still has an active worktree binding.

#### Scenario: closeout prunes stale worktree metadata before landed ref archival

- GIVEN local `task/example-fix` is already landed in `dev`
- AND its former linked worktree directory is gone
- AND `git worktree list --porcelain` still reports the branch as `prunable`
- WHEN the operator runs `python -m scripts.git.closeout_task_branch task/example-fix --delete`
- THEN the runtime MUST prune stale worktree metadata before archive/delete decisions
- AND it MUST archive and delete the landed local task ref without requiring manual metadata repair

### Requirement: Task Closeout Command Rejects Review-Required Branches

The explicit local-first task closeout command MUST fail before replay when audit evidence already
shows that the target branch requires manual review.

#### Scenario: closeout rejects stale review-required branch

- GIVEN local `task/example-fix` is unlanded in `dev`
- AND the shared task closeout classification marks that branch as review-required
- WHEN the operator runs `python -m scripts.git.closeout_task_branch task/example-fix`
- THEN the command MUST fail before integration begins
- AND it MUST report the review reason codes and divergence context

### Requirement: Dirty Task Worktrees Can Hand Off Local Scope Before Retirement

Default dirty-task handoff branch naming MUST collapse prior terminal handoff stamps before
appending the next generated `-handoff-<timestamp>` suffix.

#### Scenario: repeated handoff reuses one stable task suffix

- GIVEN the dirty source branch is already named `task/example-fix-handoff-20260401-140000`
- OR the source branch already carries multiple trailing handoff stamps from earlier recovery
- WHEN `python -m scripts.git.handoff_task_worktree task/example-fix-handoff-20260401-140000` runs without an explicit `--branch`
- THEN the generated target branch MUST keep the base `task/example-fix` identity
- AND it MUST append exactly one new `-handoff-<timestamp>` suffix
- AND it MUST NOT grow by recursively preserving earlier terminal handoff stamps in the new name

### Requirement: Task And Integration Worktree Bootstrap Reuse Shared Path And Upstream Helpers

Task and integration worktree bootstrap surfaces MUST centralize linked-worktree target-path
conflict detection, explicit branch upstream resolution, and accidental integration-upstream
clearing through one shared helper layer so local-first coordination semantics stay aligned.

#### Scenario: explicit branch callers reuse the shared upstream resolver

- GIVEN one task, integration, or archive helper needs the upstream name for a specific local branch
- WHEN it calls the shared upstream resolver with that explicit branch name
- THEN the resolver MUST inspect the named branch instead of the current HEAD branch
- AND it MUST return one stable string result that downstream bootstrap or archive flows can
  consume without `None` special cases

#### Scenario: local archive helpers avoid private Windows path dependencies

- GIVEN one task archive or shelf-recovery flow needs Windows long-path normalization
- WHEN the helper prepares local archive filesystem operations
- THEN it MUST use a public or local helper surface owned by the same module boundary
- AND it MUST NOT import private path helpers from unrelated packages just to reach Windows
  long-path behavior

### Requirement: Task Execution Registry Resolves Through The Active Runtime Context

The control plane MUST persist task-execution state through the shared agents runtime directory
resolved from the active checkout/runtime context so claims, handoffs, and executions observe one
consistent mutable state root.

#### Scenario: execution registry path reuses the shared agents runtime directory

- GIVEN a claim, execution mutation, or state reader runs from a recognizable repository checkout
- WHEN it resolves the execution registry location
- THEN it MUST derive `executions.json` from the shared agents runtime directory for that runtime
  context
- AND claim, handoff, and execution helpers MUST observe the same resolved state root

#### Scenario: active execution lookup ignores retired records

- GIVEN multiple execution records exist for one task and at least one older record is retired
- WHEN the control plane resolves the active execution for that task
- THEN it MUST prefer the latest non-retired mutable record
- AND retired records MUST NOT be projected as the live mutable execution

### Requirement: Bootstrap-Enabled Claims Rebind Through The Canonical Linked Worktree

Claim-capable entry surfaces MUST re-run a bootstrap-enabled claim from the canonical linked task
worktree before they persist mutable claim or execution state from the primary checkout.

#### Scenario: primary checkout claim replays in the task worktree

- GIVEN an operator invokes a bootstrap-enabled claim-capable CLI from the primary checkout
- WHEN the command resolves the task branch binding
- THEN it MUST create or reuse the canonical linked task worktree for that branch
- AND it MUST re-run the claim inside that linked worktree before mutable state is written
- AND a recursion guard MUST prevent the child claim from bootstrapping itself again

#### Scenario: replayed claim converges checkout metadata across claim and execution state

- GIVEN a bootstrap-enabled claim replays inside the linked task worktree
- WHEN the claim and execution records are persisted
- THEN both records MUST carry the linked worktree checkout root and checkout branch
- AND the primary checkout path MUST NOT remain as the mutable execution binding for that task
