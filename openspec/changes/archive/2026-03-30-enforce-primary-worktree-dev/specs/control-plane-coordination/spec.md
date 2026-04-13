# Delta for Control Plane Coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Primary Checkout Remains Canonical Integration Root

The repository primary checkout MUST stay on the canonical integration branch and MUST act as the
shared runtime state root for linked task worktrees.

#### Scenario: drifted primary checkout blocks claim and commit coordination

- GIVEN the primary checkout is not on the expected integration branch
- WHEN task claim, commit planning, or commit execution runs from any linked worktree
- THEN the control-plane MUST fail closed
- AND the failure MUST identify the primary checkout path and expected branch

#### Scenario: clean primary checkout can be repaired explicitly

- GIVEN the primary checkout is clean and on the wrong branch
- WHEN `python -m scripts.checks.check_primary_worktree_branch --repair` runs
- THEN it MUST switch the primary checkout back to the expected integration branch
- AND it MUST refuse repair when the primary checkout is dirty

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

#### Scenario: primary checkout cannot claim a task

- GIVEN an operator is in the primary checkout
- WHEN they attempt to claim a task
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

## MODIFIED Requirements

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

### Requirement: Isolated Worktree Control-Plane Commands Bind to the Current Checkout Root

Control-plane commands MUST resolve the current checkout root from the command working directory for
git operations and relative-path decisions, even if the loaded package came from another checkout.
Shared runtime state under `var/tools/agents/` MUST resolve under the primary checkout root so all
linked worktrees observe one board, claim, and handoff surface.

#### Scenario: linked worktree command preserves checkout identity and shared state root

- GIVEN an operator runs `python -m di_effect_cli.agents.cli ...` from a linked `git worktree`
- WHEN the control-plane resolves its paths
- THEN it MUST use the linked checkout as the current checkout root
- AND it MUST use the primary checkout as the shared `state_root`
- AND default board, claim, and handoff paths MUST live under `state_root/var/tools/agents/`

#### Scenario: non-checkout invocation falls back to the canonical installed root

- GIVEN the current working directory is not inside a recognizable repository checkout
- WHEN the control-plane resolves its checkout and state roots
- THEN it MAY fall back to the canonical installed-package checkout root
- AND that fallback MUST preserve existing non-checkout behavior
