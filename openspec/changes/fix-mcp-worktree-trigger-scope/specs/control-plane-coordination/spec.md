## ADDED Requirements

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
