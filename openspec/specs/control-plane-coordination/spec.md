# Control Plane Coordination Specification

---

## Purpose

Multi-agent coordination state, lease isolation, and master-provider rules.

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
- AND the default path MUST NOT require GitLab or any adapter-provider readiness

#### Scenario: remote or compatibility trackers remain adapter-only unless policy changes

- GIVEN `gitlab` and any compatibility providers are listed as adapter-only providers in the tracked
  policy
- WHEN those providers participate in sync or view operations
- THEN they MAY act as projection or operation adapters
- AND they MUST NOT become lifecycle authority unless the tracked policy is deliberately changed

### Requirement: Local-First Runtime Surfaces Report Mutation And Authority Planes

Local-first control-plane runtime surfaces MUST disclose when task mutation is happening under
`var/tools/control_plane/*` while executable authority is configured on another provider.

#### Scenario: doctor and status show split authority

- GIVEN work-tracking policy configures a non-local provider as the single-master provider
- AND `di-effect control-plane` is still mutating local control-plane state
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

Multi-agent coordination MUST maintain lease isolation when multiple agents operate concurrently on
the shared control-plane state.

#### Scenario: Dual-agent parallel claim and release

- GIVEN two agents with distinct AGENT_ID values
- WHEN both agents claim different tasks concurrently
- THEN the board MUST render each agent's lease independently
- AND releasing one agent's lease MUST NOT affect the other agent's lease

### Requirement: Agent Awareness Surfaces Materialize Relevant Parallel Work

Control-plane read surfaces MUST collapse shared events, leases, task relations, and handoff state
into agent-centric coordination awareness so parallel agents can see relevant foreign activity
without scanning the full board or relying on chat-local memory.

#### Scenario: status JSON exposes unread relevant coordination state

- GIVEN agent `agent-a` owns or leases tasks that share dependencies, context refs, governed
  subjects, or overlap with work from `agent-b`
- AND new note, handoff, lease, or task lifecycle events exist after `agent-a`'s last observed
  coordination marker
- WHEN `di-effect control-plane --agent agent-a status --json` renders the control-plane snapshot
- THEN the payload MUST include an awareness summary plus the current agent view
- AND the current agent view MUST include unread relevant coordination items, sync targets, and
  pending handoff or conflict signals
- AND the read surface MUST advance the observed marker after rendering

#### Scenario: generated board renders coordination radar for plain-text operators

- GIVEN one or more agents have unread, handoff-ready, or conflict-bearing coordination items
- WHEN the control-plane board is regenerated
- THEN the board MUST render a coordination radar section keyed by agent id
- AND it MUST include recent coordination events in plain text
- AND operators MUST NOT need to inspect raw chronicle rows just to understand parallel work

#### Scenario: coordination status reports bounded history policy

- GIVEN coordination state includes worktrees, OpenSpec changes, long-run checkpoints, artifacts, or
  archived history
- WHEN `di-effect repo autonomy coordination-status --output json` is emitted
- THEN the payload MUST include a bounded-history section with row limits, archive refs, summary
  strategy, and deep context commands
- AND stale or archived state MUST be referenced through archive refs rather than embedded as full
  historical text
- AND the bounded-history section MUST be read-only and MUST NOT delete or mutate coordination
  history

### Requirement: Task Contracts Use One `responsible_agent_id`

The control-plane MUST encode task-contract accountability with `responsible_agent_id`. This field
is distinct from transient lease holders and from `shared_file_owner_task_id`. The live
task-contract field MUST NOT use the ambiguous bare key `owner`.

#### Scenario: task contract keeps accountable agent separate from lease state

- GIVEN task intake records contract fields for one task
- WHEN the control-plane persists or projects task accountability
- THEN it MUST store the accountable agent under `responsible_agent_id`
- AND active lease state MUST remain separate from that task-contract field
- AND `shared_file_owner_task_id` MUST remain separate from both concepts

### Requirement: Shared Files Require One `shared_file_owner_task_id`

The control-plane MUST treat overlapping task files as blocked by default. An overlapping file
becomes intentionally shareable only when every participating task declares the file in
`shared_files` and every declaration resolves to one `shared_file_owner_task_id`. Only the task
named by `shared_file_owner_task_id` may commit that shared file.

#### Scenario: task named by `shared_file_owner_task_id` may commit an intentionally shared file

- GIVEN task `task-a` and task `task-b` both include [`pyproject.toml`](../../../pyproject.toml) in
  `task.files`
- AND both tasks declare [`pyproject.toml`](../../../pyproject.toml) in `shared_files`
- AND both tasks declare `shared_file_owner_task_id=task-a`
- WHEN `task-a` plans a commit that includes [`pyproject.toml`](../../../pyproject.toml)
- THEN the commit plan MUST allow the shared file
- AND the shared file MUST remain visible as owned shared overlap in diagnostics

#### Scenario: task outside `shared_file_owner_task_id` is rejected for a shared file

- GIVEN task `task-a` and task `task-b` both include [`pyproject.toml`](../../../pyproject.toml) in
  `task.files`
- AND both tasks declare [`pyproject.toml`](../../../pyproject.toml) in `shared_files`
- AND both tasks declare `shared_file_owner_task_id=task-a`
- WHEN `task-b` plans a commit that includes [`pyproject.toml`](../../../pyproject.toml)
- THEN the control-plane MUST reject the commit plan
- AND the rejection MUST state that only the task named by `shared_file_owner_task_id` may commit
  the shared file

#### Scenario: shared declaration without one `shared_file_owner_task_id` is invalid

- GIVEN overlapping tasks declare the same file as shared
- AND the overlapping tasks do not resolve to exactly one task id through
  `shared_file_owner_task_id`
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
- WHEN `di-effect repo workspace recover-ide-shelf --drop-source --repair-primary` runs from that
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
- WHEN `di-effect repo cleanup worktree-residue` runs
- THEN each registered worktree path MUST appear as `protected`
- AND the audit MUST include the linked branch name when that metadata is available

#### Scenario: unregistered git sibling directories stay review-only

- GIVEN a repo-named sibling directory contains `.git`
- AND that path is absent from the registered worktree set
- WHEN `di-effect repo cleanup worktree-residue` runs
- THEN the audit MUST classify that directory as `review`
- AND it MUST NOT classify that directory as `safe_to_delete`

#### Scenario: stale temp residue becomes safe only without process references

- GIVEN a repo-named temp directory is not a git checkout
- AND it is empty or older than the configured stale-age threshold
- WHEN `di-effect repo cleanup worktree-residue` runs
- THEN the audit MAY classify that directory as `safe_to_delete`
- BUT only when no running process command line references that path

#### Scenario: empty non-git sibling residue can be removed explicitly

- GIVEN a repo-named sibling directory is not registered as a worktree
- AND it does not contain `.git`
- AND it is empty
- WHEN `di-effect repo cleanup worktree-residue --apply` runs
- THEN the command MUST remove that directory
- AND the command MUST write a report listing removed paths
- AND registered worktrees and unregistered Git directories MUST NOT be removed

### Requirement: Task Contracts Persist Branch, Dependencies, And Context Refs

Task contracts MUST persist stable `task_branch`, `depends_on_task_ids`, and `context_refs` values
so parallel work stays durable across chats and worktrees.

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

### Requirement: Claim Acquisition Writes Checkout-Bound Leases

Claim acquisition MUST write durable checkout metadata into the lease and MUST reject reuse from a
different checkout.

#### Scenario: claim writes durable lease checkout metadata

- GIVEN an agent claims a task from a linked task worktree on the correct task branch
- WHEN the lease is written
- THEN it MUST persist `checkout_root`, `checkout_branch`, `checkout_kind`, `primary_root`,
  `primary_expected_branch`, and `expected_checkout_root`

#### Scenario: primary-checkout claim entry bootstraps the canonical task worktree

- GIVEN an operator is in the primary checkout on the expected integration branch
- WHEN they invoke a claim-capable control-plane entry surface with task-worktree bootstrap enabled
- THEN the control-plane MUST create or reuse the canonical linked task worktree for that task
  branch
- AND it MUST re-run claim binding from that linked worktree instead of writing a primary-checkout
  claim
- AND the resulting lease MUST record the linked worktree path as `checkout_root`

#### Scenario: direct primary-checkout claim binding remains invalid without bootstrap

- GIVEN an operator is in the primary checkout
- WHEN claim binding runs without task-worktree bootstrap
- THEN the control-plane MUST reject the claim
- AND it MUST direct the operator to the canonical task worktree path

#### Scenario: commit cannot reuse a lease from another checkout

- GIVEN a task lease was recorded from checkout `A`
- WHEN commit planning or execution runs from checkout `B`
- THEN the control-plane MUST reject the workflow
- AND it MUST require the lease to be refreshed or released first

### Requirement: Sync-State Carries A Bounded Coordination Brief

Machine-first coordination polling MUST include a bounded active hotset so agents can resume from a
small current-state card rather than loading the full board, full carrier, or stale chat history.
The hotset MUST prioritize escalated, reclaimable, claimed, and actionable coordination items before
lower-signal observations and MUST project a concrete `attention.next_action` value when attention
is required.

#### Scenario: sync-state projects active coordination hotset

- GIVEN awareness contains multiple coordination actions
- WHEN `di-effect control-plane sync-state` builds its payload
- THEN the payload MUST include a `coordination_brief`
- AND that brief MUST cap visible actions to the configured hotset size
- AND it MUST report omitted action count and archive policy for stale or resolved context

#### Scenario: hotset attention points at the highest-risk action

- GIVEN the coordination brief contains escalated or reclaimable active actions
- WHEN `di-effect control-plane sync-state --json-lines` renders the payload
- THEN the visible action list MUST rank escalated blocking actions before lower-signal actions
- AND `coordination_brief.attention.state` MUST report that attention is required
- AND `coordination_brief.attention.next_action` MUST describe the first ranked action category to
  resolve

### Requirement: Durable Task Handoffs Preserve Cross-Chat Context

Task handoffs MUST persist durable capsules so a new chat can resume work without relying on
conversation history alone.

#### Scenario: task handoff writes durable capsule and task metadata

- GIVEN a leased task has a completed step, a next action, and optional evidence or spec refs
- WHEN `task handoff` runs
- THEN the control-plane MUST write markdown and JSON handoff artifacts under the shared runtime
  state root
- AND the markdown artifact MUST remain a human-readable projection rather than a second durable
  semantic source
- AND the JSON handoff artifact MUST embed one `transition_capsule` with subject identity, actor,
  execution identity, next action, refs, and rollback hint
- AND the execution registry MUST mirror that same `transition_capsule` as its only semantic
  continuity payload
- AND task state MUST record the durable `handoff_json_ref` plus the resolved `transition_capsule`
- AND task state MUST NOT persist duplicate next-action or timestamp mirrors outside that capsule

### Requirement: Shared-Worktree Branch Switching Preserves Foreign Leases

Automatic task-branch checkout MUST be allowed only inside non-primary linked worktrees and only
when no foreign active lease shares that checkout.

#### Scenario: foreign active lease in the same checkout blocks automatic checkout

- GIVEN the current linked worktree branch is not the target task branch
- AND a foreign agent holds another active non-stale lease in the same checkout
- WHEN commit planning or execution attempts automatic branch checkout
- THEN the control-plane MUST reject the branch switch
- AND the rejection MUST direct the operator to `branch_strategy=none` or isolated worktrees

#### Scenario: foreign active lease in a different checkout does not block automatic checkout

- GIVEN the current linked worktree branch is not the target task branch
- AND foreign active leases exist only in other checkout roots
- WHEN commit planning or execution uses `branch_strategy=task`
- THEN the control-plane MAY switch to the target task branch
- AND foreign leases from other checkout roots MUST NOT block that switch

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

- GIVEN a leased task declares `commit_cadence_minutes`
- AND the task has no recent commit note within that cadence window
- WHEN diagnostics analyze the control-plane state
- THEN diagnostics MUST warn that the task missed commit cadence
- AND diagnostics MUST suggest restoring commit rhythm for that task

### Requirement: Shared-Worktree Collaboration Profiles Preserve Command-Plane Guardrail Wiring

Tracked collaboration git profiles that participate in shared-worktree commit flow MUST keep the
registered command-plane pre-commit checks and shared-worktree safety guardrails in the tracked
files.

#### Scenario: interactive and unattended profiles prepend explicit skill-activation proof

- GIVEN the tracked interactive and unattended collaboration git profiles
- WHEN the repository validates their contract
- THEN
  [`.config/tooling/control_plane/profiles/interactive.toml`][config-control-plane-interactive-precommit]
  MUST prepend `di-effect control-plane check skill-activation --working-tree-scope` in
  `pre_commit_commands`
- AND
  [`.config/tooling/control_plane/profiles/unattended.toml`][config-control-plane-unattended-precommit]
  MUST prepend `di-effect control-plane check skill-activation --working-tree-scope` in
  `pre_commit_commands`
- AND both profiles MUST keep the changed-only module-layout and private-import boundary checks
  after the skill-activation proof

#### Scenario: unattended profile stays aligned with unattended git policy semantics

- GIVEN
  [`.config/tooling/control_plane/git.unattended.toml`][config-control-plane-unattended-git-policy]
- AND
  [`.config/tooling/control_plane/profiles/unattended.toml`][config-control-plane-unattended-profile-policy]
- WHEN the repository validates their shared-worktree safety contract
- THEN the tracked unattended profile MUST preserve the same values for `branch_strategy`,
  `auto_include_unrelated`, `auto_include_untracked`, `auto_commit`, `auto_push`,
  `protect_shared_worktree_branch_switch`, and `push_cooldown_seconds`
- AND [`.config/tooling/control_plane/git.toml`](../../../.config/tooling/control_plane/git.toml),
  [`.config/tooling/control_plane/git.unattended.toml`][config-control-plane-unattended-git-guard],
  [`.config/tooling/control_plane/profiles/interactive.toml`][config-control-plane-interactive-guard],
  and
  [`.config/tooling/control_plane/profiles/unattended.toml`][config-control-plane-unattended-guard]
  MUST keep `protect_shared_worktree_branch_switch = true`

### Requirement: Isolated Worktree Control-Plane Commands Bind to the Current Checkout Root

Control-plane commands MUST resolve the current checkout root from the command working directory for
git operations and relative-path decisions, even if the loaded package came from another checkout.
Shared runtime state under `var/tools/control_plane/` MUST resolve under the primary checkout root
so all linked worktrees observe one board, claim, and handoff surface.

#### Scenario: linked worktree command preserves checkout identity and shared state root

- GIVEN an operator runs `di-effect control-plane ...` from a nested directory inside an isolated
  `git worktree`
- WHEN the control-plane resolves its paths
- THEN it MUST use the linked checkout as the current checkout root
- AND it MUST use the primary checkout as the shared `state_root`
- AND default board, claim, and handoff paths MUST live under `state_root/var/tools/control_plane/`

#### Scenario: runtime override preserves shared state semantics

- GIVEN `CONTROL_PLANE_RUNTIME_DIR` points to an explicit runtime artifact directory
- WHEN the control-plane resolves board, claim, handoff, heartbeat, and lock paths
- THEN those runtime artifacts MUST use `CONTROL_PLANE_RUNTIME_DIR` as their root
- AND Chronicle and checkout/state-root resolution MUST remain bound to the shared repository state
- AND the durable handoff locator MUST remain `handoff_json_ref` rather than one derivation from a
  repo-relative default runtime path

#### Scenario: non-checkout invocation falls back to the canonical installed root

- GIVEN the current working directory is not inside a recognizable repository checkout
- WHEN the control-plane resolves its checkout and state roots
- THEN it MAY fall back to the canonical installed-package checkout root
- AND that fallback MUST preserve existing non-checkout behavior

#### Scenario: task-worktree post-create commands bind to the target checkout runtime

- GIVEN `di-effect repo task-worktree create task/example-fix` creates or reuses a linked task
  worktree from a different checkout
- AND the parent process environment still points `DI_EFFECT_REPO_ROOT`, `PYTHONPATH`, or
  `DI_EFFECT_PYTHON` at the parent checkout
- WHEN post-create control-plane initialization, project-local MCP sync, or optional IDE bootstrap
  commands run for the linked task worktree
- THEN the child command environment MUST bind `DI_EFFECT_REPO_ROOT`, `PYTHONPATH`, and PATH to the
  target worktree
- AND it MUST NOT inherit a current-interpreter binding that forces the target wrapper back to the
  parent checkout
- AND current-checkout activation MUST load command modules from the target worktree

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

The primary checkout MUST remain the shared coordination root on the integration branch and MUST NOT
be used to create tracked repository commits through ordinary commit, `cherry-pick`, merge commit,
or rebase-created commit entrypoints. Agent-facing tracked workflow instructions and thin host
adapters MUST redirect tracked repo changes into linked task worktrees before implementation
continues and MUST mirror the tracked branch-role contract for local versus remote publication.

#### Scenario: tracked entrypoints preserve local-only branch roles

- GIVEN tracked agent or host entrypoint guidance tells contributors how to perform tracked repo
  changes
- WHEN the local agent-guide contract is validated
- THEN those entrypoints MUST state that `task/*` and `integration/*` remain local-only branches
- AND they MUST identify `submit/*` as the only developer-publishable remote review branch
- AND they MUST direct remote review publication to
  `di-effect repo task-branch export-submit task/<task-id> --push`
- AND they MUST direct local closure to
  `di-effect repo task-branch closeout task/<task-id> [--delete] [--promote-master]`

### Requirement: Local Branch Promotion Uses a Dedicated Integration Worktree

Local branch integration and release promotion MUST run through one dedicated linked integration
worktree so the primary checkout stays on the canonical integration branch and remains a
coordination-only root. Internal replay and fast-forward git plumbing for that promotion path MUST
isolate repository hook execution so local hook side effects cannot mutate the worktree during
integration itself. Local branch-publication guards, local audit surfaces for forbidden published
remote-tracking refs, and reviewed promotion checks for the tracked `submit/* -> dev -> master`
lifecycle MUST derive branch-role decisions from the same canonical evaluator so local-first and
hosted collaboration cannot drift.

#### Scenario: local audit surfaces forbidden published remote residue

- GIVEN locally tracked remote refs include published `task/example-fix` or `integration/dev`
- WHEN `di-effect repo branch audit-forbidden-remote` runs
- THEN the report MUST classify those refs as forbidden published remote branches
- AND it MUST recommend the canonical `git push <remote> --delete <branch>` cleanup command
- AND it MUST NOT require network access, fetch, prune, or remote mutation

#### Scenario: strict audit fails closed while preserving the report

- GIVEN the local audit finds at least one forbidden published remote branch
- WHEN `di-effect repo branch audit-forbidden-remote --strict` runs
- THEN the command MUST still write the machine-readable report
- AND it MUST return non-zero

### Requirement: Explicit Task Ref Archive Cleanup Preserves Recovery

The repository MUST provide one explicit local-first task-ref archive cleanup surface that preserves
recoverable history before optional local ref deletion. Task-branch closeout preservation MUST also
provide bounded maintenance for duplicate evidence.

#### Scenario: default archive roots stay unique across repeated local cleanup runs

- GIVEN an operator runs the default task-ref archive cleanup flow without an explicit archive root
- AND one earlier cleanup run in the same second already populated the default timestamped archive
  root under `preservation-<repo>`
- WHEN the next cleanup run starts
- THEN the runtime MUST allocate a distinct off-repo preservation batch root for the later run
- AND it MUST preserve the earlier archive payload instead of failing because the first batch root
  already exists

#### Scenario: preservation GC removes only duplicate task-head evidence

- GIVEN multiple preservation batches contain the same task archive directory and the same
  `branch-head.txt` value
- WHEN `di-effect repo task-branch preservation-gc --apply` runs
- THEN it MUST keep the newest matching task/head preservation entry
- AND it MAY remove older duplicate task directories and any now-empty batch directories
- AND it MUST NOT remove unique task/head preservation evidence

### Requirement: Local-First Authority Projection Uses Repo Workflow Surface

Local-first control-plane runtime surfaces MUST keep task mutation local. Provider projection MUST
run through the registered work-tracking workflow command surface, which defaults to dry-run.

#### Scenario: workflow projection dry-run plans provider mutations without writing the target

- GIVEN local runtime task state exists under `control_plane`
- WHEN an operator runs
  `di-effect repo workflow projection --source-provider control_plane --target-provider gitlab
  --dry-run`
- THEN the command MUST load source and target provider task state
- AND it MUST write a report describing planned create, update, transition, or close-stale actions
- AND it MUST NOT mutate the target provider

#### Scenario: workflow projection apply performs provider mutations explicitly

- GIVEN valid source and target providers are configured and ready
- WHEN an operator runs
  `di-effect repo workflow projection --source-provider control_plane --target-provider gitlab
  --apply`
- THEN the command MAY create, update, transition, or close target-provider tasks to match source
  task state
- AND it MUST persist a machine-readable projection report

#### Scenario: local control-plane surfaces do not own provider projection

- GIVEN the configured authority plane is `control_plane`
- WHEN local-first control-plane command surfaces handle task lifecycle, claim, release, note, or
  status operations
- THEN they MUST NOT perform provider projection side effects
- AND provider projection MUST remain routed through the registered work-tracking workflow command
  surface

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

- GIVEN the current linked checkout root already has a foreign non-stale lease for another task
- WHEN an operator claims a different task from that same checkout
- THEN the control-plane MUST reject the claim
- AND the rejection MUST direct the operator to isolated linked task worktrees

#### Scenario: claim overlapping foreign active files without shared ownership is rejected

- GIVEN the target task overlaps files with a foreign active leased task
- AND the overlapping files do not resolve through a valid shared-file ownership contract
- WHEN claim acquisition runs
- THEN the control-plane MUST reject the claim before writing the lease

#### Scenario: claim overlapping foreign active files with valid shared ownership is allowed

- GIVEN the target task overlaps files with a foreign active leased task
- AND all overlapping files are declared in `shared_files`
- AND the overlapping tasks resolve to one `shared_file_owner_task_id`
- WHEN claim acquisition runs
- THEN the control-plane MAY write the lease
- AND diagnostics MUST continue to surface the overlap as intentional shared ownership

#### Scenario: stale lease takeover records evidence without process termination

- GIVEN the target task already has a lease file older than its declared TTL
- WHEN claim acquisition runs with explicit force intent and a non-empty force note
- THEN the control-plane MUST validate the stale lease and force note before replacing lease state
- AND the replacement lease MUST record previous task, agent, checkout, branch, execution, TTL, age,
  lease path, and takeover kind
- AND the lease-acquire event MUST carry the same takeover evidence
- AND claim acquisition MUST NOT terminate local app-server, IDE, terminal, or chat processes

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
only clean landed linked task worktrees and archives the backing local `task/*` ref before optional
local ref deletion.

#### Scenario: retirement accepts patch-equivalent landed task branches

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND local `dev` already contains patch-equivalent copies of every remaining task branch commit
- WHEN the operator runs `di-effect repo task-worktree retire task/example-fix`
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

Task-closeout audit MUST treat stale `prunable` Git worktree metadata as ref-only residue instead of
a live active task worktree.

#### Scenario: audit reports a landed prunable task worktree as ref-only residue

- GIVEN local `task/example-fix` still exists as a local task ref
- AND `git worktree list --porcelain` marks the former linked task checkout as `prunable`
- AND local `dev` already contains every remaining task patch
- WHEN `di-effect repo task-branch audit-closeout` runs
- THEN the report MUST classify that branch from ref state rather than active worktree state
- AND it MUST keep the branch eligible for canonical local-first closeout
- AND the reason codes MUST surface the stale `prunable` metadata for reviewability

### Requirement: Explicit Task Closeout Reuses Local Integration And Cleanup Helpers

Mutating local-first task closeout MUST prune stale worktree metadata before deciding whether a
landed task branch still has an active worktree binding. It MUST also treat Git-confirmed empty
replay commits as already absorbed by the current integration tree when the local integration pass
has otherwise completed without conflict.

#### Scenario: closeout prunes stale worktree metadata before landed ref archival

- GIVEN local `task/example-fix` is already landed in `dev`
- AND its former linked worktree directory is gone
- AND `git worktree list --porcelain` still reports the branch as `prunable`
- WHEN the operator runs `di-effect repo task-branch closeout task/example-fix --delete`
- THEN the runtime MUST prune stale worktree metadata before archive/delete decisions
- AND it MUST archive and delete the landed local task ref without requiring manual metadata repair

#### Scenario: closeout skips absorbed replay commit and retires source worktree

- GIVEN local `task/example-fix` has one source commit whose final file effect already exists in
  local `dev` through different commits
- AND `git cherry` still reports the source commit as non-patch-equivalent
- AND `git cherry-pick` stops during closeout because the selected replay commit is now empty
- WHEN the operator runs `di-effect repo task-branch closeout task/example-fix --delete`
- THEN the runtime MUST skip the empty replay commit through Git's cherry-pick sequencer
- AND it MUST complete the local integration pass without creating an empty commit
- AND it MUST retire the clean source task worktree
- AND it MUST archive the source task ref before deleting the local ref
- AND it MUST preserve non-empty cherry-pick conflicts as closeout failures

### Requirement: Task Closeout Command Rejects Review-Required Branches

The explicit local-first task closeout command MUST fail before replay when audit evidence already
shows that the target branch requires manual review.

#### Scenario: closeout rejects stale review-required branch

- GIVEN local `task/example-fix` is unlanded in `dev`
- AND the shared task closeout classification marks that branch as review-required
- WHEN the operator runs `di-effect repo task-branch closeout task/example-fix`
- THEN the command MUST fail before integration begins
- AND it MUST report the review reason codes and divergence context

### Requirement: Dirty Task Worktrees Can Hand Off Local Scope Before Retirement

Default dirty-task handoff branch naming MUST collapse prior terminal handoff stamps before
appending the next generated `-handoff-<timestamp>` suffix.

#### Scenario: repeated handoff reuses one stable task suffix

- GIVEN the dirty source branch is already named `task/example-fix-handoff-20260401-140000`
- OR the source branch already carries multiple trailing handoff stamps from earlier recovery
- WHEN `di-effect repo task-worktree handoff task/example-fix-handoff-20260401-140000` runs without
  an explicit `--branch`
- THEN the generated target branch MUST keep the base `task/example-fix` identity
- AND it MUST append exactly one new `-handoff-<timestamp>` suffix
- AND it MUST NOT grow by recursively preserving earlier terminal handoff stamps in the new name

### Requirement: Task And Integration Worktree Bootstrap Reuse Shared Path And Upstream Helpers

Task and integration worktree bootstrap surfaces MUST centralize linked-worktree target-path
conflict detection and accidental integration-upstream clearing through one shared helper layer so
local-first coordination semantics stay aligned.

#### Scenario: task and integration bootstrap share target-path conflict checks

- GIVEN task or integration bootstrap evaluates a candidate linked-worktree path
- WHEN that path is already bound to another non-empty worktree location
- THEN both surfaces MUST apply the same target-path conflict semantics
- AND both surfaces MUST reject the conflicting path with equivalent remediation

#### Scenario: task and integration bootstrap share upstream-clearing semantics

- GIVEN task or integration bootstrap repairs branch metadata
- AND the branch accidentally points its upstream at `dev` or `origin/dev`
- WHEN upstream repair runs
- THEN both surfaces MUST use the same upstream-target detection and clearing semantics
- AND ordinary task or integration status MUST remain isolated from integration-branch ahead/behind
  noise

### Requirement: Program-Level Continuity Surfaces Bind The Active Slice

Tracked handoff and checkpoint surfaces MUST record the active change, active semantic slice, proof
closure, and next action so cross-chat recovery does not depend on hidden session history.

#### Scenario: handoff records active change and active slice

- GIVEN a leased task or worktree is paused during one kernel-convergence slice
- WHEN the operator writes the tracked handoff or checkpoint artifact
- THEN the artifact MUST record the active OpenSpec change slug
- AND it MUST record the active semantic slice identifier
- AND it MUST record the exact next action required to resume that slice

#### Scenario: new session resumes the same slice without chat history

- GIVEN a new chat or new operator resumes work from tracked continuity artifacts
- WHEN they reconstruct the current state
- THEN the active change, active slice, and proof closure MUST be recoverable from tracked
  repository artifacts
- AND the workflow MUST NOT require hidden chat-local memory to decide the next step

### Requirement: Collaboration Profiles Use Registered Command-Plane Guards

Shared-worktree collaboration profiles MUST express commit-time guardrails through registered
command-plane checks rather than a retired universal-gate entrypoint.

#### Scenario: interactive and unattended profiles start with skill activation

- GIVEN the tracked interactive and unattended collaboration profiles
- WHEN pre-commit command contracts are validated
- THEN the first pre-commit command MUST be
  `di-effect control-plane check skill-activation --working-tree-scope`
- AND the profile MUST retain changed-only module-layout and private-import checks after that
  skill-activation proof

### Requirement: Hook Entrypoints Avoid Authority-Confusing Facades

Extensionless Git hook entrypoints MUST remain self-contained command surfaces and MUST NOT depend
on a public helper facade solely to load private hook runtime code.

#### Scenario: hook entrypoint bootstraps its own import path

- GIVEN an extensionless tracked Git hook entrypoint executes from the repository root
- WHEN it needs to import its private hook implementation
- THEN it MUST perform only the minimal local import-path bootstrap in the entrypoint
- AND it MUST call the private implementation directly
- AND the repository MUST NOT retain a public hook-loading facade for that purpose

#### Scenario: retired hook facade stays absent

- GIVEN repository facade-residue probes scan tracked hook and policy surfaces
- WHEN the probes look for the retired hook-loading facade pattern
- THEN they MUST find no live facade import or wrapper path
- AND hook command-plane validation MUST still pass

### Requirement: Generated IDE State Refreshes Git-Observed Metadata

Generated IDE settings sync MUST refresh the Git index after writing tracked settings so governance
checks in the same run observe current file metadata.

#### Scenario: IDE sync write refreshes Git index

- GIVEN the IDE settings sync command writes a tracked settings file
- WHEN the write completes
- THEN the runtime MUST refresh the Git index for the written path
- AND subsequent changed-scope checks MUST see current metadata without requiring manual Git refresh
  commands

### Requirement: Local Runtime Residue Uses Registered Var Subjects

Hook runtime cache and lock files MUST be written under registered `var/` subjects so pre-policy
hook activity cannot recreate noncanonical runtime trees.

#### Scenario: hook runtime state uses canonical var path

- GIVEN a hook runtime needs cache or lock state before the full policy profile starts
- WHEN it computes the runtime state path
- THEN the path MUST resolve under the registered autonomy runtime subject
- AND var-layout governance MUST NOT observe noncanonical hook runtime residue

### Requirement: Coordination Lifecycle Events Are Transition-Idempotent

The local-first control-plane runtime MUST append durable coordination lifecycle events only when a
lifecycle fact transitions, not merely because a derived coordination action is re-projected or
reopened with the same claim identity.

#### Scenario: same reclaimable claim reopens without duplicate event

- GIVEN a persisted coordination action is inactive
- AND the record already has `claimed_reclaimable=true`
- AND the record has a `claimed_by_agent_id`, `claimed_ts`, and `claim_reclaimable_observed_ts`
- WHEN the same action key reappears with the same `claimed_by_agent_id` and `claimed_ts`
- THEN the runtime MUST preserve the original `claim_reclaimable_observed_ts`
- AND it MUST NOT append another `coordination.reclaimable` event

#### Scenario: new reclaimable claim still emits an event

- GIVEN a persisted coordination action was previously reclaimable for one claim identity
- WHEN the action reappears with a different `claimed_ts` or claim owner
- THEN the runtime MUST treat the claim as a new lifecycle transition
- AND it MUST append one `coordination.reclaimable` event

### Requirement: Observation Finalization Acknowledges Post-Sync Events

Observation finalization MUST acknowledge the latest event marker after view synchronization has
completed.

#### Scenario: view sync emits lifecycle rows after the initial acknowledgement

- GIVEN a control-plane command acknowledges the selected agent
- AND view synchronization appends coordination lifecycle events
- WHEN observation finalization completes
- THEN the selected agent heartbeat MUST acknowledge the latest post-sync event marker
- AND final view refresh MUST run without emitting another lifecycle-event pass

#### Scenario: observe returns current after derived sync

- GIVEN an agent runs `di-effect control-plane observe`
- WHEN the observe command synchronizes derived coordination views
- THEN the command MUST return an agent view with `observation_state=current`
- AND immediately polling `di-effect control-plane sync-state` MUST NOT report
  `selected-agent-unread` solely from lifecycle rows emitted by the observe command itself

### Requirement: Locked Task Worktrees Are Retained During Closeout

Task-closeout tooling MUST treat a locked linked `task/*` worktree as explicit local retention state
and MUST NOT retire that worktree or delete its branch while the lock remains.

#### Scenario: audit classifies landed locked task worktree as retained

- GIVEN a linked `task/example` worktree is locked with Git worktree metadata
- AND the branch patch is already landed in the primary integration branch
- WHEN task-closeout audit classifies local task branches
- THEN the audit entry MUST be classified as `retained_worktree`
- AND the audit entry MUST expose `worktree_locked=true`
- AND the audit entry MUST expose the lock reason when one exists
- AND the audit entry MUST NOT recommend a closeout or retirement command

#### Scenario: explicit closeout rejects retained worktree retirement

- GIVEN a linked `task/example` worktree is locked
- WHEN an operator invokes task-branch closeout for `task/example`
- THEN the command MUST fail before removing the worktree
- AND it MUST preserve the local task branch
- AND the failure MUST tell the operator to unlock the worktree before retirement

#### Scenario: landed-task retirement rejects locked worktree

- GIVEN a linked `task/example` worktree is locked
- AND the branch patch is already landed in the primary integration branch
- WHEN landed-task retirement targets `task/example`
- THEN the command MUST fail before removing the worktree
- AND it MUST preserve the local task branch
- AND the failure MUST tell the operator to unlock the worktree before retirement

### Requirement: Worktree Bootstrap Keeps MCP Runtime Preparation Explicit

Task-worktree bootstrap MUST keep repo-local MCP config convergence and MCP runtime preparation
separate from baseline task-worktree creation. Default task-worktree creation MUST NOT sync
project-local MCP client configs, create repo-local MCP config targets, or create/validate the
repo-local MCP venv unless the operator explicitly requests the MCP action.

#### Scenario: default task-worktree creation avoids MCP bootstrap

- GIVEN an operator runs `di-effect repo task-worktree create task/example-fix`
- WHEN post-create actions run
- THEN the flow MUST initialize task-worktree control-plane state
- AND it MUST NOT sync repo-local MCP client configs
- AND the task-worktree create flow MUST NOT install MCP runtime dependencies by default

#### Scenario: operator requests MCP client config sync

- GIVEN an operator runs
  `di-effect repo task-worktree create task/example-fix --mcp-sync-local-clients`
- WHEN post-create actions run
- THEN the flow MUST sync repo-local MCP client configs without `--ensure-venv`
- AND it MUST NOT install MCP runtime dependencies

#### Scenario: operator requests MCP venv bootstrap

- GIVEN an operator runs `di-effect repo task-worktree create task/example-fix --mcp-ensure-venv`
- WHEN post-create actions sync repo-local MCP configs
- THEN the sync MUST include `--ensure-venv`

### Requirement: Residual Task Worktree Retirement Is Explicit

Task-worktree retirement MUST preserve clean residual task refs before deletion. It MUST require
normal landing by default, and it MUST require an explicit preservation-only flag before removing a
clean unlanded task worktree that an operator has manually reviewed as superseded or already
reconciled.

#### Scenario: unlanded task worktree retirement defaults to blocked

- GIVEN a clean task worktree is checked out on a branch not landed in `dev`
- WHEN an operator runs `di-effect repo task-worktree retire task/example-fix`
- THEN the command MUST fail before removing the worktree or deleting the ref

#### Scenario: operator explicitly archives a reviewed unlanded residual worktree

- GIVEN a clean task worktree is checked out on a branch not landed in `dev`
- WHEN an operator runs
  `di-effect repo task-worktree retire task/example-fix --preserve-unlanded --delete`
- THEN the command MUST archive the local task ref into a verified bundle
- AND it MUST remove the task worktree
- AND it MUST delete the local task ref only after archive verification succeeds

### Requirement: Task Worktree Post-Create Modules Are Role Scoped

Task-worktree post-create implementation modules MUST be explicitly registered and named by their
owned responsibility. Generic mixed-duty modules such as `commands.py` MUST NOT hold post-create
control-plane, MCP, IDE, environment, or launcher behavior.

#### Scenario: a new post-create module is added

- GIVEN a contributor adds an implementation module under the task-worktree post-create package
- WHEN task-worktree surface governance runs
- THEN the actual module list MUST match the registered implementation surface
- AND post-create action modules MUST remain role-scoped by file name

### Requirement: Checkout Hooks Do Not Create Repo-Local MCP Targets

Post-checkout MCP convergence MUST be a best-effort repair for existing repo-local MCP config
targets. It MUST NOT create missing repo-local MCP config files as a side effect of ordinary branch
checkout.

#### Scenario: checkout without repo-local MCP targets skips convergence

- GIVEN no repo-local MCP config target exists in the checkout
- WHEN the post-checkout hook runs
- THEN it MUST skip repo-local MCP inspection and sync
- AND it MUST NOT create repo-local MCP config targets

#### Scenario: checkout with existing repo-local MCP target repairs drift

- GIVEN a repo-local MCP config target already exists in the checkout
- AND the rendered config is drifted
- WHEN the post-checkout hook runs
- THEN it MAY sync the existing target as best-effort repair

### Requirement: Coordination Carriers Stay Context-Bounded

Control-plane coordination carriers MUST bound high-cardinality projections while preserving enough
metadata for operators to see when data was truncated. Agent-facing coordination projections MUST
also separate active work, retained evidence, and disposable runtime residue.

#### Scenario: new Chronicle rows preview high-cardinality references

- GIVEN a Chronicle projection contains more reference values than the configured preview limit
- WHEN the projection writes `inscription_refs` or `paths`
- THEN the row MUST store only a bounded preview for that field
- AND it MUST store the full field count
- AND it MUST mark the field as truncated

#### Scenario: legacy Chronicle rows compact during loading

- GIVEN an existing Chronicle file contains legacy rows with unbounded `inscription_refs` or `paths`
- WHEN a control-plane read surface loads Chronicle rows
- THEN the returned row MUST contain bounded previews for those fields
- AND it MUST preserve full count and truncation metadata
- AND loading MUST NOT physically rewrite the Chronicle file

#### Scenario: generated board renders bounded file previews

- GIVEN a task contract contains many file paths
- WHEN generated board task views render the task
- THEN the board MUST render a bounded file preview
- AND it MUST NOT inline the full high-cardinality file list into the board carrier

#### Scenario: coordination status reports lifecycle storage health

- GIVEN an agent asks for autonomy coordination status before continuing a long-running batch
- WHEN the status payload is emitted
- THEN it MUST include a read-only storage health summary for preservation bundles, repo-local
  runtime storage, and sibling `di-effect*` directory residue
- AND it MUST report duplicate preservation evidence as reclaimable storage rather than active work
- AND it MUST keep retained `design-prep` worktree state as monitor-only unless another dirty task
  worktree is present

#### Scenario: transition Chronicle payload reference carriers are bounded

- GIVEN a transition Chronicle projection receives more payload reference values than the configured
  preview limit
- WHEN the projection writes transition `payload` fields such as `files`, `paths`,
  `inscription_refs`, `changed_files`, or `final_changed_files`
- THEN the nested payload field MUST store only a bounded preview
- AND the nested payload MUST store the full field count
- AND the nested payload MUST mark the field as truncated

#### Scenario: legacy Chronicle payload references compact during loading

- GIVEN an existing Chronicle file contains legacy transition rows with unbounded payload reference
  fields such as `files`, `paths`, `inscription_refs`, `changed_files`, or `final_changed_files`
- WHEN a control-plane read surface loads Chronicle rows
- THEN the returned nested payload field MUST contain a bounded preview
- AND it MUST preserve full count and truncation metadata
- AND loading MUST NOT physically rewrite the Chronicle file

#### Scenario: physical compaction rewrites nested Chronicle payload references

- GIVEN the shared Chronicle file contains rows with unbounded transition payload reference fields
- WHEN an operator runs `di-effect control-plane compact`
- THEN the compacted Chronicle file MUST store bounded previews for those nested payload fields
- AND the archived original MUST retain the pre-compaction rows

### Requirement: Chronicle Physical Compaction Is Explicit And Recoverable

Physical Chronicle compaction MUST be an explicit control-plane operation that supports dry-run
inspection and archives the original file before rewriting it.

#### Scenario: dry-run reports compaction impact without rewriting

- GIVEN the shared Chronicle file contains rows that can be compacted
- WHEN an operator runs `di-effect control-plane compact --dry-run --json`
- THEN the command MUST report row counts, changed row counts, truncation counts, original bytes,
  compacted bytes, and bytes saved
- AND it MUST NOT rewrite the Chronicle file

#### Scenario: compaction archives the original before rewrite

- GIVEN the shared Chronicle file contains rows that can be compacted
- WHEN an operator runs `di-effect control-plane compact`
- THEN the command MUST write an archive copy of the original Chronicle file
- AND it MUST replace the live Chronicle with compacted rows only after the archive write succeeds

#### Scenario: compaction summary tolerates partial runtime payloads

- GIVEN the compaction runtime returns a non-mapping result or omits optional numeric summary fields
- WHEN an operator runs `di-effect control-plane compact` in plain terminal mode
- THEN the command MUST render default status and count values without failing
- AND JSON mode MUST continue to emit the raw compaction result

### Requirement: Mutating Coordination Fails Closed On Unsafe Worktree Context

Control-plane mutation readiness MUST fail closed when shared worktree context is unsafe for local
coordination mutation.

#### Scenario: peer dirty worktree blocks mutation readiness

- GIVEN a non-current linked worktree has uncommitted tracked, untracked, or staged changes
- WHEN mutating control-plane readiness is evaluated
- THEN readiness MUST report `peer_dirty_worktree`
- AND mutation MUST be blocked until the peer worktree is resolved

#### Scenario: current worktree mutation-disabled marker blocks mutation readiness

- GIVEN the current checkout contains `var/tools/control_plane/MUTATION_DISABLED.json`
- WHEN mutating control-plane readiness is evaluated
- THEN readiness MUST report `current_worktree_mutation_disabled`
- AND mutation MUST be blocked until the marker is intentionally resolved

### Requirement: Task Worktree Bootstrap Failure Disables Local Mutation

Task worktree bootstrap MUST persist a mutation-disabled marker when post-create setup fails after a
worktree has been created.

#### Scenario: post-create failure writes mutation-disabled marker

- GIVEN task worktree creation reaches the post-create setup phase
- AND the post-create setup fails
- WHEN the create command reports the failure
- THEN it MUST write `var/tools/control_plane/MUTATION_DISABLED.json` in the created worktree
- AND the marker MUST include enough failure detail for readiness and remediation surfaces
- AND the recovery command MUST be derived through the task-worktree post-create owner helper

### Requirement: Stale Presence Does Not Create Live Coordination Edges

File-backed agent presence older than the stale-presence retention threshold MUST be archived before
live coordination awareness is computed.

#### Scenario: stale presence is archived and excluded from live state

- GIVEN a file-backed presence record is older than the stale-presence retention threshold
- WHEN presence state is loaded for coordination awareness
- THEN the stale presence file MUST move under `presence/archive/`
- AND it MUST NOT create a live coordination edge
- AND the archived record MUST remain available for recovery or audit

### Requirement: Collaboration Session Has One Coordinator

Each active collaboration session MUST have exactly one coordinator responsible for ordering, scope
splitting, role assignment, handoff quality, proof closure, and closeout readiness.

#### Scenario: session ordering has one owner

- GIVEN multiple agents or humans can participate in one governed transition
- WHEN the transition is active
- THEN the session MUST identify one coordinator
- AND worker roles MUST execute bounded tasks under that coordinator's role plan rather than
  independently inventing task truth

#### Scenario: coordinator is not a semantic owner

- GIVEN a coordinator routes work across subjects and agents
- WHEN subject meaning, accepted architecture, proof verdict, or Chronicle facts are needed
- THEN the coordinator MUST defer to the subject owner, accepted normative records, evidence, and
  Chronicle
- AND coordinator state MUST NOT outrank Tao, ADR, DEC, OpenSpec, owner contracts, or judged facts

### Requirement: Mutation-Capable Governance Requires Safe Coordination State

The control plane MUST fail closed before mutation-capable governance modes are promoted when dirty
peer worktrees, unbounded carriers, mutation-disabled markers, or stale presence can make shared
state unsafe.

#### Scenario: dirty peer blocks block or auto promotion

- GIVEN a peer worktree has unresolved dirty state
- WHEN a governance runtime is configured for block or auto mode
- THEN promotion to that mutation-capable behavior MUST be blocked or explicitly break-glass
  governed
- AND observe or advise behavior MAY continue when it does not mutate shared state

#### Scenario: optional observe and advise adapters do not bypass mutation safety

- GIVEN observe or advise runtime adapters can scan, run proofs, publish evidence refs, publish
  Chronicle refs, or publish projection refs
- WHEN dirty peer worktrees or mutation-disabled markers are present
- THEN those adapters MUST NOT promote the transition to block, auto, rollback, or mutation-capable
  behavior
- AND any shared-state writes still require the same safe coordination state as other
  mutation-capable governance paths

#### Scenario: real Chronicle compaction waits for safe workspace state

- GIVEN Chronicle or control-plane carrier compaction would rewrite shared local runtime state
- WHEN dirty peer worktrees or mutation-disabled markers are present
- THEN the runtime MUST use dry-run reporting or fail closed
- AND it MUST NOT perform real compaction until the unsafe peer state is resolved or explicitly
  governed

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, status JSON, and capsule carriers MUST remain bounded
previews with artifact references for deep recovery. Agent-facing continuation tooling MUST also
expose retained design-prep state as bounded, read-only evidence that can be mined without merging
the retained worktree. Task convergence profiles, status task payloads, and awareness task reports
MUST expose typed completion claims as bounded projections over existing closeout, Chronicle,
public-ref, and remote-CI proof evidence rather than as a new lifecycle authority.

#### Scenario: board does not become a full memory dump

- GIVEN many stale peers, handoffs, notes, or coordination edges exist
- WHEN board or status renders default human or agent context
- THEN the surface MUST summarize counts, blockers, next actions, and artifact refs
- AND high-cardinality details MUST be truncated or moved to referenced artifacts with counts and
  truncation metadata

#### Scenario: handoff packet records proof and closeout fields

- GIVEN a task is handed off or paused
- WHEN its handoff packet is written
- THEN it MUST include next action, owner surface, proof closure, proof commands, closeout commands,
  changed paths, blockers, assumptions, and rollback notes when applicable
- AND missing required closeout fields MUST keep the task visibly not closeout-ready

#### Scenario: autonomy coordination status is read-only and bounded

- GIVEN a repository has task worktrees, active OpenSpec changes, or a long-run checkpoint
- WHEN an agent invokes `di-effect repo autonomy coordination-status`
- THEN the command MUST emit a bounded status projection with counts, current branch/head, dirty
  worktree summaries, active OpenSpec change ids, and the latest long-run checkpoint summary
- AND the command MUST NOT mutate control-plane state, worktrees, checkpoints, branches, providers,
  or OpenSpec files

#### Scenario: retained design-prep worktree is monitored without blocking

- GIVEN a repository has an intentionally retained dirty design-prep worktree
- AND no ordinary dirty peer task or integration worktree requires intervention
- WHEN an agent invokes `di-effect repo autonomy coordination-status`
- THEN `attention.state` MUST report `monitor`
- AND `attention.reason` MUST report `retained-design-prep-worktree`
- AND the command MUST continue to expose the dirty design-prep worktree in the bounded worktree
  summary

#### Scenario: ordinary dirty peer worktree still requires attention

- GIVEN a repository has a dirty non-current task or integration worktree that is not design-prep
- WHEN an agent invokes `di-effect repo autonomy coordination-status`
- THEN `attention.state` MUST report `attention-required`
- AND `attention.reason` MUST report `dirty-peer-worktree`

#### Scenario: design-prep extraction ledger classifies retained quarry paths

- GIVEN a repository retains `task/kernel-convergence-design-prep` as dirty target-design quarry
- WHEN an agent invokes `di-effect repo task-branch design-prep-ledger`
- THEN the command MUST write a read-only extraction ledger with per-path classification counts
- AND it MUST compare dirty design-prep paths with current `dev` to identify already absorbed
  material
- AND it MUST classify post-LTS/P312 target material separately from current epoch-compatible
  candidates
- AND it MUST NOT mutate worktrees, branches, OpenSpec files, or design-prep files

#### Scenario: design-prep terminal account closes the unbounded quarry

- GIVEN the design-prep extraction ledger has classified dirty quarry paths
- WHEN an agent invokes `di-effect repo task-branch design-prep-terminal`
- THEN the command MUST write a read-only terminal account with disposition counts for all ledger
  classifications
- AND it MUST separate already absorbed, useful design fact, epoch candidate, post-LTS deferred, and
  rejected material
- AND it MUST report whether the retained dirty worktree is ready for deletion
- AND it MUST NOT mutate worktrees, branches, OpenSpec files, or design-prep files

#### Scenario: design-prep terminal slices bound future absorption work

- GIVEN a design-prep terminal account has queued, deferred, closed, or review-required dispositions
- WHEN an agent invokes `di-effect repo task-branch design-prep-slices`
- THEN the command MUST write a read-only slice report grouped by disposition, top-level path, and
  OpenSpec requirement
- AND the default report MUST exclude closed dispositions from the active queue
- AND it MUST distinguish current-LTS actionable slices from post-LTS deferred or review-required
  material
- AND it MUST NOT mutate worktrees, branches, OpenSpec files, or design-prep files

#### Scenario: design-prep resolutions close queued paths without mutating the quarry

- GIVEN a design-prep terminal account has queued paths
- AND tracked resolution decisions exist for some paths
- WHEN an agent invokes `di-effect repo task-branch design-prep-resolutions`
- THEN the command MUST write a read-only resolution report with decision counts, applied counts,
  stale decision counts, and blocking validation errors
- AND `di-effect repo task-branch design-prep-terminal` MUST apply valid resolution decisions to
  terminal dispositions
- AND `di-effect repo task-branch design-prep-slices` MUST reflect those terminal dispositions
- AND none of those commands MUST mutate worktrees, branches, OpenSpec files, or design-prep files

#### Scenario: stale small design-prep slices close through tracked decisions

- GIVEN a retained design-prep path is a stale tool/runtime guide, stale root test bootstrap
  candidate, or generated report
- WHEN the path is recorded in the design-prep resolution ledger with decision `rejected`
- THEN terminal accounting MUST convert that path to `closed_rejected`
- AND the default slice queue MUST exclude that path from active work
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: task convergence distinguishes local completion from publication completion

- GIVEN a task convergence profile is derived from a handoff-ready task
- AND the task closeout plan is closeout-ready
- AND matching Chronicle evidence exists for the task id or task branch
- WHEN an agent or status consumer inspects the convergence profile
- THEN `completion_claims.local_task_complete.ready` MUST be true
- AND the local task completion claim MUST include supporting proof references from the existing
  closeout plan when present
- AND the local task completion claim MUST include bounded Chronicle evidence refs
- AND `completion_claims.publication_complete.ready` MUST remain false until explicit publication
  proof is available
- AND the local task completion claim MUST report `publication_complete` as a stronger unsatisfied
  claim

#### Scenario: missing closeout contract fields block local completion

- GIVEN a task convergence profile is derived from a handoff-ready task
- AND the existing closeout plan reports missing closeout contract fields
- WHEN an agent or status consumer inspects the convergence profile
- THEN `completion_claims.local_task_complete.ready` MUST be false
- AND its blocking gaps MUST include the missing closeout contract fields
- AND the claim MUST NOT imply that the task is locally complete

#### Scenario: status JSON exposes typed completion claims

- GIVEN `di-effect control-plane status --json` renders a task with a closeout plan
- WHEN the task payload is emitted
- THEN the task payload MUST include `completion_claims`
- AND `completion_claims.local_task_complete` MUST be derived from the same closeout and Chronicle
  evidence rules as the task convergence profile
- AND `completion_claims.publication_complete` MUST remain false until explicit publication proof is
  available

#### Scenario: publication completion becomes ready only with public ref and CI proof

- GIVEN a task convergence profile or status JSON task payload includes a closeout-ready task
- AND the task branch exists in the local Git graph
- AND the task branch is an ancestor of current local `origin/dev` and `origin/master`
- AND retained remote CI evidence contains successful observations for those current public ref SHAs
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be true
- AND the publication claim MUST include proof references for the public refs and retained remote CI
  evidence

#### Scenario: unpublished task branch blocks publication completion

- GIVEN a task convergence profile or status JSON task payload includes a locally complete task
- AND retained remote CI evidence contains successful public ref observations
- BUT the task branch is not contained by current local `origin/dev` or `origin/master`
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be false
- AND the publication claim MUST report public-ref containment gaps

#### Scenario: awareness task reports expose typed completion claims

- GIVEN coordination awareness builds a task report for a task with a closeout plan
- WHEN the awareness payload is assembled
- THEN the task report MUST include `completion_claims`
- AND those claims MUST be derived from the same closeout, Chronicle, and publication proof rules as
  status JSON and task convergence profiles

#### Scenario: unknown workspace cleanliness blocks publication completion

- GIVEN a locally complete task has public ref, retained remote CI proof, and Chronicle evidence
- BUT Git dirty-state inspection cannot prove the local worktree is clean
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be false
- AND the publication claim MUST report `workspace_clean` as a blocking gap

#### Scenario: missing Chronicle evidence blocks local completion

- GIVEN a task convergence profile is derived from a handoff-ready task
- AND the task closeout plan is closeout-ready
- BUT no matching Chronicle evidence exists for the task id or task branch
- WHEN completion claims are projected
- THEN `completion_claims.local_task_complete.ready` MUST be false
- AND its blocking gaps MUST include `chronicle_evidence`
- AND the claim MUST NOT treat closeout-plan prose alone as judged execution truth

#### Scenario: publication completion becomes ready only with public ref, CI, and Chronicle proof

- GIVEN a task convergence profile or status JSON task payload includes a closeout-ready task
- AND the task branch exists in the local Git graph
- AND the task branch is an ancestor of current local `origin/dev` and `origin/master`
- AND retained remote CI evidence contains successful observations for those current public ref SHAs
- AND matching Chronicle evidence exists for the task id or task branch
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be true
- AND the publication claim MUST include proof references for the public refs and retained remote CI
  evidence
- AND the publication claim MUST include bounded Chronicle evidence refs

#### Scenario: completion-claim Chronicle fixtures use canonical JSONL boundaries

- GIVEN tests synthesize Chronicle rows for task convergence completion-claim projections
- WHEN those fixtures write JSONL evidence files
- THEN they MUST use the canonical test JSONL writer helpers
- AND they MUST NOT compose JSON strings with direct text-boundary file writes

### Requirement: Agent Handoff Uses Compact Workcell Context

Agentic transition work MUST prefer compact workcell context over full run payloads when continuing
across chats or workers.

#### Scenario: handoff packet fits one transition context

- GIVEN a transition run payload exists
- WHEN an agent needs to continue the task in another context
- THEN the agent SHOULD hand off the workcell projection plus validation evidence
- AND the workcell MUST include enough subject, contract, proof, provider membrane, and side-effect
  semantics to avoid rereading the full run payload unless deeper inspection is needed

### Requirement: Design-Prep Resolution Ledger Supports Scoped Selectors

The design-prep terminal accounting layer MUST support auditable resolution decisions for exact
paths and relative path prefixes, while keeping the retained design-prep worktree read-only.

#### Scenario: exact path resolution overrides a broader prefix resolution

- GIVEN a tracked design-prep resolution for `path_prefix = "scripts/"`
- AND a tracked design-prep resolution for `path = "scripts/checks/check_doc.py"`
- WHEN terminal accounting evaluates `scripts/checks/check_doc.py`
- THEN it MUST apply the exact-path resolution
- AND it MUST NOT apply the broader prefix resolution to that path

#### Scenario: prefix resolution applies to matching terminal entries

- GIVEN a tracked design-prep resolution for `path_prefix = "scripts/"`
- AND the retained design-prep terminal ledger contains multiple paths under `scripts/`
- WHEN terminal accounting builds dispositions
- THEN every matching `scripts/` path MUST receive the prefix resolution disposition
- AND the resolution report MUST expose the number of matched terminal paths

#### Scenario: invalid or duplicate scoped selectors are rejected

- GIVEN a tracked design-prep resolution row has neither `path` nor `path_prefix`
- OR it declares both `path` and `path_prefix`
- OR another row declares the same selector kind and selector value
- WHEN the resolution ledger is built
- THEN the row MUST report an error
- AND the invalid or duplicate row MUST NOT apply to terminal dispositions

### Requirement: Design-Prep Generated Artifact Resolutions Stay Evidence-Only

Generated documentation and report artifacts from the retained design-prep quarry MUST NOT become
source-of-truth absorption material when current `dev` can regenerate those artifacts from owner
truth.

#### Scenario: generated artifact families are rejected as direct absorption candidates

- GIVEN the retained design-prep terminal ledger contains generated documentation, API reference, or
  report artifact paths
- AND current `dev` has an owner-truth generation flow for those artifacts
- WHEN tracked design-prep resolutions classify those paths
- THEN the generated artifact paths MAY be rejected as direct absorption candidates
- AND the retained quarry MAY remain available as historical evidence for future source-level review

#### Scenario: substantive source material remains queued

- GIVEN the retained design-prep terminal ledger also contains source docs, rules, skills, package
  modules, or tests
- WHEN generated artifact resolutions are applied
- THEN those substantive source paths MUST remain queued unless they have their own explicit
  resolution evidence

### Requirement: Design-Prep Triage Report Buckets Remaining Work

The design-prep coordination tooling MUST expose a compact, read-only triage report that groups
retained terminal entries by semantic follow-up category and recommended next action.

#### Scenario: open terminal entries are grouped without mutating quarry state

- GIVEN retained design-prep terminal entries remain open
- WHEN `di-effect repo task-branch design-prep-triage` builds a report
- THEN the report MUST group entries by semantic category, disposition group, and top-level path
- AND each bucket MUST include a bounded path preview and recommended next action
- AND the command MUST NOT mutate the retained design-prep worktree, branches, or OpenSpec state

#### Scenario: closed entries are excluded by default

- GIVEN retained design-prep terminal entries include closed absorbed or rejected material
- WHEN the triage report runs without `--include-closed`
- THEN closed entries MUST be excluded from the report
- AND `--include-closed` MAY include them for audit use

### Requirement: Design-Prep Planning Archive Resolutions Stay Evidence-Only

Historical planning archive material from the retained design-prep quarry MUST remain evidence-only
when current planning authority already resolves conflicts in favor of active blueprint documents.

#### Scenario: planning archive quarry paths close through tracked decisions

- GIVEN retained design-prep terminal entries are under `docs/planning/archive/` or
  `docs/planning/archive/`
- AND current planning guidance declares those archive surfaces historical when they conflict with
  active operations blueprints
- WHEN tracked design-prep resolutions classify those paths with decision `rejected`
- THEN terminal accounting MUST convert those paths to `closed_rejected`
- AND the default triage report MUST exclude those paths from open follow-up buckets
- AND the retained design-prep worktree MUST NOT be mutated

### Requirement: Design-Prep Stable Path Metadata Resolutions Preserve Active Directives

Tracked design-prep resolution decisions MUST allow stale docs metadata variants to close as
evidence-only when absorbing them would remove active agent directive stable paths.

#### Scenario: directive-regressing stable-path metadata closes through an exact decision

- GIVEN a retained design-prep terminal entry for `docs/_meta/stable_paths.toml`
- AND the retained variant removes active directive stable paths used by current agent entrypoints
- WHEN a tracked exact-path resolution classifies that path with decision `rejected`
- THEN terminal accounting MUST convert that path to `closed_rejected`
- AND the default triage report MUST keep unrelated docs metadata paths open
- AND the retained design-prep worktree MUST NOT be mutated

### Requirement: Design-Prep Stale Config Slices Close Through Exact Decisions

The design-prep terminal accounting layer MUST support exact tracked decisions that close small
config-policy paths when current `dev` already owns the canonical surface or the retained variant
would regress command-plane guidance.

#### Scenario: absorbed config paths map to canonical current surfaces

- GIVEN retained design-prep terminal entries for retired team-template config paths
- AND current `dev` owns the same role-matrix semantics under `.config/tooling/control_plane/team/`
- WHEN tracked exact-path resolutions classify those retained paths with decision `absorbed`
- THEN terminal accounting MUST convert those paths to `closed_absorbed`
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: stale config readmes close as rejected guidance

- GIVEN retained design-prep terminal entries for IDE or lint configuration READMEs
- AND those retained variants point to retired scripts, just aliases, or stale path guidance
- WHEN tracked exact-path resolutions classify those paths with decision `rejected`
- THEN terminal accounting MUST convert those paths to `closed_rejected`
- AND unrelated config-policy paths MUST remain queued
- AND the retained design-prep worktree MUST NOT be mutated

### Requirement: Design-Prep Stale Command-Policy Configs Stay Evidence-Only

Tracked design-prep resolution decisions MUST allow exact stale command-policy config variants to
close as rejected evidence when absorbing them would regress current command-plane, provider, lint,
CLI, or module-boundary policy.

#### Scenario: stale command-policy config paths close through exact decisions

- GIVEN retained design-prep terminal entries for command-policy config files
- AND current `dev` owns newer command-plane, Python epoch, provider, lint, CLI, and module-boundary
  policy for those subjects
- WHEN tracked exact-path resolutions classify the stale retained variants with decision `rejected`
- THEN terminal accounting MUST convert those paths to `closed_rejected`
- AND the default triage report MUST exclude those paths from open config-policy follow-up buckets
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: possible future-value config deltas remain queued

- GIVEN other retained design-prep config-policy entries may contain future design material or
  implementation candidates
- WHEN stale command-policy config decisions are applied
- THEN unrelated config-policy paths MUST remain queued
- AND their next action MUST require a dedicated review or implementation slice

### Requirement: Design-Prep Owner-Surface Design Facts Close Through Filtered Resolutions

The design-prep terminal accounting layer MUST support filtered tracked resolution batches that
close current-LTS owner-surface design facts without mutating the retained design-prep worktree or
closing implementation candidate slices.

#### Scenario: operations design facts close as absorbed evidence

- GIVEN retained design-prep terminal entries under `docs/operations/`
- AND those entries are classified as `useful_design_fact`
- AND those entries do not require OpenSpec
- WHEN tracked filtered prefix resolutions are applied
- THEN terminal accounting MUST convert those entries to `closed_absorbed`
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: OpenSpec rules and skills design facts close through live owner surfaces

- GIVEN retained design-prep terminal entries under `openspec/`, `rules/`, or `skills/`
- AND those entries are classified as `useful_design_fact`
- AND those entries require OpenSpec
- WHEN tracked filtered prefix resolutions are applied
- THEN terminal accounting MUST convert those entries to `closed_absorbed`
- AND live specs, rules, and skills MUST remain the current authority
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: epoch implementation candidates remain queued

- GIVEN retained design-prep terminal entries under `packages/` or `tests/`
- AND those entries are classified as `python_epoch_candidate`
- WHEN design-fact owner-surface resolutions are applied
- THEN those implementation candidate entries MUST NOT match the design-fact resolutions
- AND the slice queue MUST keep them visible for later proofed implementation work

### Requirement: Retained Design-Prep Resolution Queues Stay Machine-Closable

Retained design-prep terminal queues MUST close current-LTS candidates through tracked resolution
rules with explicit evidence, without mutating the retained worktree or restoring retired executable
surfaces.

#### Scenario: epoch candidate rules require scoped filters

- GIVEN a design-prep terminal entry is classified as a epoch-compatible candidate
- WHEN a tracked resolution rule closes that entry through a path prefix
- THEN the rule MUST include classification, top-level, and OpenSpec-requirement filters
- AND the rule MUST include an explicit reason, evidence refs, resolver id, and date

#### Scenario: stale retained topology closes without copying code

- GIVEN retained design-prep epoch candidates point at retired agents, scripts, DocOS, flat repo
  helpers, or pre-convergence work-tracking layouts
- WHEN current `dev` already owns the behavior through canonical package-owned modules and specs
- THEN terminal accounting MUST close those retained paths as absorbed or rejected with evidence
- AND it MUST NOT copy those retained files into current LTS code

#### Scenario: deferred post-LTS material keeps design-prep retained

- GIVEN terminal accounting still contains deferred post-LTS entries after current-LTS candidate
  closure
- WHEN the execution capsule summarizes design-prep readiness
- THEN `ready_for_deletion` MUST remain false
- AND the retained design-prep worktree MUST remain protected for future planning

### Requirement: Experiment Lanes Coordinate Candidate Task Worktrees

The control-plane coordination model MUST support bounded experiment lanes for PoC work that needs
multiple candidate implementations before final task closeout. Experiment lanes MUST remain
subordinate to OpenSpec change authority, local control-plane task state, and the existing `task/*`,
`integration/*`, and `submit/*` branch-role contract.

#### Scenario: experiment brief gates candidate mutation

- GIVEN a governed change needs competing PoC candidates before implementation
- WHEN the coordinator opens an experiment lane
- THEN the change design MUST include an experiment brief with the question, baseline ref, candidate
  list, timebox, metrics, required proof commands, and promotion criteria
- AND candidate mutation MUST NOT begin until the brief names the authority surface that will record
  the winner or rejection decision

#### Scenario: candidates stay inside task branch authority

- GIVEN an experiment lane has multiple candidate implementations
- WHEN candidate worktrees are created
- THEN each candidate MUST use a `task/*` branch and linked task worktree
- AND candidate branches MUST NOT introduce new public branch roles such as `poc/*`, `experiment/*`,
  or `trial/*`
- AND candidate branches MUST NOT be published remotely as review branches

#### Scenario: comparison evidence is retained before winner selection

- GIVEN candidate worktrees have produced proof results
- WHEN the coordinator compares candidates
- THEN the comparison MUST reference retained evidence under `var/evidence/` or `var/artifacts/`
- AND the comparison MUST include enough matrix context to distinguish pass, warning, failure,
  migration cost, and known policy gaps without relying on transient terminal output
- AND chat-only summaries MUST NOT be sufficient to choose a winner

#### Scenario: read-only report precedes experiment mutation

- GIVEN an experiment lane exists for a governed change
- WHEN the coordinator inspects candidate status or comparison readiness
- THEN the report MUST be available through the unified `di-effect` command plane
- AND the report MUST be read-only over local Git state, worktree status, and retained evidence refs
- AND the report MUST identify candidate remote-publication policy gaps without deleting or
  rewriting refs

#### Scenario: closure audit gates winner absorption

- GIVEN an experiment lane has a selected winner candidate
- WHEN the coordinator prepares winner absorption
- THEN the unified command plane MUST provide a read-only closure audit that summarizes candidate
  evidence, remote-publication gaps, selected winner presence, and non-winning candidate
  dispositions
- AND strict audit mode MUST return non-zero unless the lane is ready for winner absorption
- AND the audit MUST write retained JSON under `var/artifacts/experiments/<slug>/` without mutating
  refs, worktrees, OpenSpec, or control-plane state

#### Scenario: winner absorption uses normal closeout

- GIVEN one candidate is selected as the experiment winner
- WHEN the implementation is prepared for closeout or remote review
- THEN the winning candidate MUST be absorbed into the normal task-branch closeout path
- AND any remote review MUST use the existing `submit/*` export path
- AND the experiment lane MUST record the winner decision in the OpenSpec change design or a
  relevant decision record when contract authority changes

#### Scenario: losing candidates close as evidence

- GIVEN one or more candidate worktrees are not selected
- WHEN the experiment lane closes
- THEN each non-winning candidate MUST receive an explicit disposition such as `rejected`,
  `superseded`, or `deferred`
- AND the disposition MUST include a reason and evidence reference
- AND clean unlanded candidate worktrees MUST be preserved or retired through the existing
  task-worktree retirement policy rather than deleted silently

### Requirement: Experiment Lanes Retain Autonomous Evidence Artifacts

Experiment lanes MUST retain enough local artifacts for humans and agents to repeat the hypothesis,
candidate generation, comparison, winner decision, loser disposition, audit, and retrospective
without relying on chat memory or terminal scrollback.

#### Scenario: retained plan precedes autonomous candidate selection

- GIVEN an experiment lane is opened for autonomous or semi-autonomous PoC work
- WHEN the coordinator initializes the lane
- THEN the lane MUST write a retained plan artifact under `var/artifacts/experiments/<slug>/`
- AND the plan MUST include hypothesis, success criteria, evaluation rubric, planned candidates or
  matrix axes, and the artifact refs that subsequent reports will use
- AND a single-candidate lane MUST include an explicit single-candidate justification before it can
  satisfy comparison readiness

#### Scenario: bounded matrix creates local task candidates

- GIVEN a lane declares repeated matrix axes such as data model and execution timing
- WHEN the matrix is expanded
- THEN every expanded candidate MUST use a local `task/<slug>/candidate/<candidate>` branch
- AND the expansion MUST be capped by an explicit maximum candidate count
- AND the matrix command MUST write a retained matrix artifact before the lane is compared

#### Scenario: comparison records absorption metrics

- GIVEN candidate task branches exist for an experiment lane
- WHEN the comparison report is built
- THEN the report MUST include retained evidence state, policy state, selection state, changed path
  counts, proof/docs/spec path counts, additions, deletions, risk labels, and absorption risk
- AND the report MUST remain read-only over refs, worktrees, OpenSpec state, and control-plane state

#### Scenario: strict audit requires retained decision context

- GIVEN a winner candidate is selected
- WHEN strict experiment audit runs
- THEN readiness MUST require a valid plan, retained candidate evidence, a retained comparison
  decision naming the winner, no remote candidate publication gaps, and complete loser dispositions
- AND strict audit MUST reject a single-candidate lane unless the plan includes the retained
  justification

#### Scenario: retrospective closes the evidence loop

- GIVEN an experiment lane has produced comparison and audit evidence
- WHEN the coordinator records the lane retrospective
- THEN the retrospective MUST write retained JSON and Markdown artifacts under
  `var/artifacts/experiments/<slug>/`
- AND the retrospective MUST reference plan, status, comparison, audit, and retrospective artifact
  paths
- AND the retrospective MUST NOT replace OpenSpec, ADR, DEC, task closeout, or `submit/*` review
  authority when those records are required

[config-control-plane-interactive-guard]: ../../../.config/tooling/control_plane/profiles/interactive.toml
[config-control-plane-interactive-precommit]: ../../../.config/tooling/control_plane/profiles/interactive.toml
[config-control-plane-unattended-git-guard]: ../../../.config/tooling/control_plane/git.unattended.toml
[config-control-plane-unattended-git-policy]: ../../../.config/tooling/control_plane/git.unattended.toml
[config-control-plane-unattended-guard]: ../../../.config/tooling/control_plane/profiles/unattended.toml
[config-control-plane-unattended-precommit]: ../../../.config/tooling/control_plane/profiles/unattended.toml
[config-control-plane-unattended-profile-policy]: ../../../.config/tooling/control_plane/profiles/unattended.toml
