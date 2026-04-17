# Proof Lane Execution Specification

---

## Purpose

How proof lanes execute safely, batch work, and verify end-to-end operational flows.

---

## Requirements

### Requirement: Pre-commit Uses a Safe File-Scoped Fast Path

The repository pre-commit hook MUST prefer explicit file-scoped execution only when staged
files do not overlap unstaged working-tree edits, MUST narrow autofix-only retries to the
auto-fixed file set, and MUST default ordinary local commit traffic to a tracked fast-lane
config with host-preferred execution while preserving the canonical full config and Docker
fallback for heavy enforcement. When that fast-lane config is selected, the hook MUST keep
hook-applied modification detection scoped to the resolved file set instead of probing the
entire repository diff surface.

#### Scenario: No staged or unstaged overlap

- GIVEN a commit with staged files that have no overlapping unstaged edits
- WHEN `.githooks/pre-commit` selects its execution mode
- THEN it MUST invoke the file-scoped fast path
- AND the hook reports that the fast path was used
- AND the hook MUST select the tracked fast-lane config unless heavy enforcement is enabled
- AND it MUST prefer host execution when the local pre-commit toolchain is available

#### Scenario: Overlap forces staged-index fallback

- GIVEN staged files that also have unstaged working-tree edits
- WHEN the pre-commit hook evaluates the target set
- THEN it MUST fall back to staged-index execution
- AND changed-file manifest synchronization remains correct after autofixes

#### Scenario: Windows argv limit forces staged-index fallback

- GIVEN staged files with no unstaged overlap
- AND the file-scoped pre-commit command would exceed the Windows process argv limit
- WHEN `.githooks/pre-commit` selects its execution mode
- THEN it MUST fall back to staged-index execution
- AND the hook reports that file-scoped mode was unsafe for the platform

#### Scenario: Autofix-only retry narrows to modified files

- GIVEN a file-scoped pre-commit run fails only because hook fixers modified tracked files
- WHEN `.githooks/pre-commit` stages those files and retries the hook lane
- THEN it MUST rerun only the auto-fixed file subset
- AND it MUST preserve the broader original scope when any non-autofix failure is present

#### Scenario: Heavy enforcement selects the canonical full config

- GIVEN `DI_EFFECT_PRE_COMMIT_ENFORCE_HEAVY=1` or `DI_EFFECT_PRE_COMMIT_ENFORCE_DOC_HEAVY=1`
- WHEN [`.githooks/pre-commit`](../../../.githooks/pre-commit) resolves the pre-commit config path
- THEN it MUST use [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)
- AND the fast-lane config MUST remain a default local optimization rather than a heavy-proof
  replacement

#### Scenario: Docker fallback remains available for fast-lane commits

- GIVEN the default fast lane is selected
- AND the operator forces Docker-backed execution or the host pre-commit toolchain is absent
- WHEN `.githooks/pre-commit` resolves its runtime path
- THEN it MUST fall back to Docker-backed execution
- AND the fast-lane config MUST still remain the selected proof surface unless heavy
  enforcement is enabled

#### Scenario: Fast-lane runner avoids repository-wide diff probes

- GIVEN [`.githooks/pre-commit`](../../../.githooks/pre-commit) selects
  [`.pre-commit-fast.yaml`](../../../.pre-commit-fast.yaml)
- AND the hook has a resolved changed-file manifest for the current scope
- WHEN it dispatches the fast-lane pre-commit runner
- THEN hook-applied modification detection MUST be limited to the resolved scope files
- AND the runner MUST continue using pre-commit-managed hook environments and file selectors
- AND the canonical full config MUST remain on stock pre-commit orchestration semantics

### Requirement: Changed-Only Hook Batches Respect Stable Package Boundaries

Changed-only Python hook execution MUST batch targets by a stable package boundary when it cannot safely run on exact file arguments alone.

#### Scenario: Hook run spans multiple package files

- GIVEN a changed-only hook invocation with Python files from multiple packages
- WHEN target batches are computed
- THEN the batcher MUST group the files by `packages/<name>` boundaries
- AND the hook runtime avoids oversized single-process analysis graphs

### Requirement: Opportunity Sync Full-Chain Verification

Opportunity sync pipelines MUST be validated through a full collect->score->select->sync->verify
cycle that can complete in pure-local mode through `control_plane` without requiring GitLab or
YouTrack readiness.

#### Scenario: auto provider resolves to ready control plane for local-first sync

- GIVEN `sync_skill_evolution_tasks` or `sync_refactor_opportunity_tasks` runs with
  `--work-provider auto`
- AND the local `control_plane` provider is ready
- WHEN provider resolution runs
- THEN the effective provider MUST be `control_plane`
- AND reports MUST record `work_provider_requested=auto`,
  `work_provider_resolution=auto_ready`, and
  `work_provider_resolution_reason=local_first_control_plane`

#### Scenario: explicit hosted provider override remains explicit

- GIVEN an operator passes `--work-provider gitlab` or `--work-provider youtrack`
- WHEN provider resolution runs
- THEN the effective provider MUST stay on the requested provider
- AND the report MUST record `work_provider_resolution=explicit`

### Requirement: Docker-Backed Hook Lanes Resolve Canonical Tools Env

Docker-backed git hook lanes MUST resolve the canonical repository tools env file before any Docker Compose command needed to inspect, start, or execute the gate service.

#### Scenario: Local tools env overlay is available

- GIVEN `.config/env/tools/.env.tools.local` exists
- WHEN `pre-commit` or `pre-push` builds its Docker Compose command
- THEN the hook MUST pass that file as the compose env source
- AND the gate MUST use the tracked local overlay values for compose interpolation

#### Scenario: Tracked example defaults provide the fallback

- GIVEN `.config/env/tools/.env.tools.local` is absent
- AND [`.config/env/tools/.env.tools.example`](../../../.config/env/tools/.env.tools.example)
  exists
- WHEN the hook builds its Docker Compose command
- THEN the hook MUST fall back to the tracked example env file
- AND contributors MUST NOT need to export tracked autonomy defaults into the process environment

#### Scenario: Compose subcommands reuse one resolved env source

- GIVEN a hook needs to run `docker compose ps`, `docker compose up`, and `docker compose exec`
- WHEN it builds those commands from the shared compose command helper
- THEN each command MUST use the same resolved canonical env file
- AND setup hints emitted by the hook MUST reference the same env-loading contract

### Requirement: Docker Shadow Execution Isolated And POSIX-Compatible

Docker-backed shadow execution MUST isolate default shadow worktrees per invocation, MUST use a
POSIX-compatible tracked entrypoint inside gate containers, MAY reuse one explicit shadow root only
when the active hook batch proves that the affected commands share the same host-visible repo
snapshot boundary, and MAY promote one repo-stable cached shadow root across invocations only when
the runtime records enough repo and Docker state to refresh that root before any later git-aware
step observes host mutations.

#### Scenario: shadow materialization may reuse the source git object store through alternates

- GIVEN `scripts.run.run_docker_shadow_exec` materializes one shadow workspace
- AND the runtime can resolve the source git object directory for the active execution path
- WHEN it prepares the shadow repo metadata
- THEN it MAY omit `.git/objects/**` from the copied shadow snapshot
- AND it MUST write `.git/objects/info/alternates` so the shadow repo can still read the
  source object store
- AND git-aware proof commands inside the shadow repo MUST preserve the same observable repo
  behavior as the previous full-copy implementation

#### Scenario: shadow materialization falls back when alternates are unavailable

- GIVEN `scripts.run.run_docker_shadow_exec` cannot resolve the source git object directory
- WHEN it materializes the shadow workspace
- THEN it MUST fall back to copying git metadata, including the object store, into the
  shadow snapshot
- AND the proof lane MUST remain functionally equivalent to the pre-optimization runtime

#### Scenario: pre-commit reuses one prepared shadow root only until host mutation

- GIVEN `.githooks/pre-commit` runs its docker-backed semantic batch for one hook invocation
- AND the universal-gate mirror and the first pre-commit hook run observe the same host-visible
  repo snapshot
- WHEN the hook prepares one explicit shadow root for that batch
- THEN the mirror MAY reuse that prepared shadow root
- AND the first pre-commit hook run MAY reuse the same prepared root even when it later syncs
  worktree edits back to the host
- BUT if the hook stages autofixed files on the host before another docker-backed rerun
- THEN the next rerun MUST rematerialize the explicit shadow root before executing again

#### Scenario: cached shadow roots refresh minimal repo state before cross-invocation reuse

- GIVEN `scripts.run.run_docker_shadow_exec` receives one explicit repo-stable shadow root that was
  prepared by an earlier invocation
- AND the runtime retained the previous source HEAD, dirty-path set, and Docker alternates metadata
  for that root
- WHEN a later git-aware invocation requests refreshable reuse of that root
- THEN the runtime MUST refresh the changed worktree paths plus the minimal `.git` metadata
  contract required by the next git-aware step
- AND it MUST delete cached state and fall back to full materialization when any retained refresh
  prerequisite is missing, stale, or no longer matches the running gate container

#### Scenario: direct gate-container exec remains semantically equivalent to compose exec

- GIVEN the Docker gate service is already running and the runtime can resolve its container id
- WHEN a hook or script issues another Docker-backed proof command against that same service
- THEN the runtime MAY invoke the command through a direct `docker exec` path instead of
  `docker compose exec`
- AND forwarded environment variables and observable command behavior MUST remain equivalent to the
  compose-based contract
- AND the runtime MUST fall back to the compose-based path when container resolution is unavailable

### Requirement: OpenSpec Full-Chain Drill Exercises CLI, MCP, And Runtime Contracts

The repository MUST provide one retained OpenSpec full-chain drill that reuses official
CLI validation, official schema and template surfaces, native MCP smoke, bridge-status
capture, runtime contract checks, and reusable host or container execution evidence as
one portable verification chain.

#### Scenario: Drill composes official CLI and host MCP proof

- GIVEN a maintainer runs the retained OpenSpec full-chain drill
- WHEN the drill executes its reusable steps
- THEN it MUST call official OpenSpec CLI validation surfaces and the tracked MCP smoke
  surface for the `openspec` server
- AND the retained host MCP proof MUST include an actual `openspec` MCP tool invocation
  rather than a readiness snapshot alone

#### Scenario: Drill can retain container MCP proof through the tracked runtime

- GIVEN the tracked [`tools/agentic`](../../../tools/agentic/) Docker runtime is available for the
  drill
- WHEN the drill verifies runtime-backed MCP proof
- THEN it MUST execute the same `python -m di_effect_tooling.mcp smoke --servers openspec`
  contract inside the tracked `openspec` compose service
- AND the retained report MUST preserve the container result as a separate evidence step

#### Scenario: Drill retains bridge-status evidence separately

- GIVEN the retained drill verifies MCP bridge behavior
- WHEN it records supporting evidence
- THEN it MUST retain bridge-status metadata as a separate diagnostic artifact or report
  section
- AND bridge-status evidence MUST remain distinguishable from host or container MCP
  invocation evidence

#### Scenario: Drill reuses runtime contract validation

- GIVEN the repository publishes Docker and runtime contracts for OpenSpec-capable
  tooling
- WHEN the retained drill verifies runtime readiness
- THEN it MUST reuse the existing runtime contract check surface
- AND the retained drill MUST include the outcome in its consolidated verdict

### Requirement: Repo Proof Surfaces Are Typed And Composable

The repository MUST classify tests, examples, scripts, and tools through explicit proof-surface contracts so proof lanes compose from declared `ProofSet`, `Narrative`, `Action`, and `EnvironmentShell` roles rather than from auxiliary-directory assumptions alone.

#### Scenario: Proof planning uses declared surface roles

- GIVEN a change touches files under [`tests/`](../../../tests/), [`examples/`](../../../examples/),
  [`scripts/`](../../../scripts/README.md), or [`tools/`](../../../tools/README.md)
- WHEN a proof lane is selected or generated
- THEN the planner MUST resolve the touched surfaces through their declared proof, narrative, action, or environment roles
- AND the lane MUST NOT treat those directories as undifferentiated auxiliary residue

#### Scenario: Runtime shells participate in retained proof

- GIVEN a proof drill depends on a tool runtime or container shell
- WHEN the lane composes validation steps
- THEN the environment shell MUST contribute explicit runtime and evidence edges
- AND the retained evidence MUST show which shell proved which realization surface

### Requirement: Proof Lanes Emit Liveness Signals During Silent Long-Running Work

The repository MUST keep interactive proof lanes observable during silent long-running commands by
streaming subprocess output when available and emitting periodic liveness messages when output is
temporarily absent.

#### Scenario: pre-commit command stays silent long enough to require a heartbeat

- GIVEN `.githooks/pre-commit` launches a long-running subprocess
- AND the subprocess emits no output for longer than the configured heartbeat interval
- WHEN the hook waits for completion
- THEN the hook MUST emit a liveness message that names the still-running command
- AND any configured timeout MUST remain opt-in rather than enabled by default

#### Scenario: shared evidence session runs without an evidence log directory

- GIVEN `EvidenceSession.run_command()` executes a long-running subprocess
- AND no evidence log handle is configured
- WHEN the subprocess stays silent between output events
- THEN the command output MUST still stream to stdout
- AND the session MUST still emit heartbeat or timeout messages through the shared runtime surface

### Requirement: New-Branch Pre-Push Preserves Diff-Aware Scope

The repository pre-push hook MUST preserve diff-aware scope for new-branch pushes when it can
derive a merge-base from the tracked remote default head.

#### Scenario: new branch push resolves scope from remote default head

- GIVEN a push updates a local branch whose remote SHA is the zero object
- AND `refs/remotes/origin/HEAD` resolves to a tracked remote default branch
- WHEN `.githooks/pre-push` computes changed files
- THEN it MUST derive a fork-point or merge-base from that default branch to the local commit
- AND the hook MUST diff from that base to the local commit before deciding whether template checks
  are required

### Requirement: Strict Pre-Push Uses Direct Host-Safe Proof Steps When Available

The repository strict pre-push lane MUST decompose hosted-template validation, changed-only policy,
and changed-test proof into direct host-safe steps whenever those proof surfaces are explicitly marked
host-safe, rather than routing the same proof back through Docker-first CI orchestration.

#### Scenario: strict pre-push skips Docker gate for host-safe direct proof

- GIVEN strict pre-push enables universal-gate planning, hosted CI template checks, changed-only
  policy, and changed-test proof
- AND every runnable strict pre-push step is declared host-safe by the tracked execution-boundary
  policy
- WHEN `.githooks/pre-push` selects its execution plan
- THEN it MUST skip Docker gate startup
- AND it MUST execute the direct proof commands instead of wrapping them through
  `run_ci_pipeline --mode fast --check-hosted-templates`

### Requirement: Collaboration Rewrite Probes Respect Known Changed Scope

The repository collaboration-hardening rewrite probes MUST honor the shared changed-files manifest
when the current scope is known, skipping unrelated rewrite probes while remaining conservative when
scope is unavailable.

#### Scenario: rewrite probes skip when changed scope misses governance surfaces

- GIVEN `scripts.maintenance.harden_collaboration` receives a concrete
  `DI_EFFECT_CHANGED_FILES_MANIFEST`
- AND no changed path touches the configured opportunity-engine governance surfaces
- WHEN the rewrite probes are evaluated
- THEN the script MUST record a pass outcome that explains the scope skip
- AND it MUST avoid executing the expensive rewrite probe commands

#### Scenario: rewrite probes stay conservative when scope is unknown

- GIVEN `scripts.maintenance.harden_collaboration` does not receive a concrete changed-files
  manifest
- WHEN the rewrite probes are evaluated
- THEN the script MUST run the rewrite probe commands conservatively
- AND it MUST continue validating rewrite drift before declaring success

#### Scenario: rewrite governance logic can live in the tooling library surface

- GIVEN collaboration hardening needs reusable contract or rewrite-probe helpers
- WHEN the repository factors that logic out of the script entrypoint
- THEN the reusable helpers MAY live under `di_effect_tooling.repo`
- AND the script entrypoint MUST retain the orchestration responsibility instead of importing
  private helpers from another script module

### Requirement: Full Policy Mode Reuses Safe Read-Only Acceleration

The repository MUST limit bounded read-only parallelism, cache-backed env overrides, and equivalent
repo-backed discovery or single-pass read accelerators in `python -m scripts.run.run_policy --mode full`
to optimizations that preserve repo-wide proof scope.

#### Scenario: full mode batches read-only steps in parallel

- GIVEN `python -m scripts.run.run_policy --mode full`
- AND a policy group contains read-only steps that do not mutate shared state
- WHEN the runtime builds the execution batch
- THEN it MAY execute those steps in bounded parallel workers
- AND the retained timing evidence MUST still represent the same full-scan proof surface

#### Scenario: full mode reuses cache-backed overrides without changing coverage

- GIVEN a read-only full-mode step has a cache-backed environment override that is already accepted
  for faster lanes
- WHEN that override is marked safe for full-mode reuse
- THEN `run_policy --mode full` MAY apply the same override
- AND the step MUST still verify the full repository scope rather than a changed-only subset

#### Scenario: full mode reuses repo-backed import-boundary discovery without narrowing scope

- GIVEN [`scripts/checks/check_import_boundary_contracts.py`](../../../scripts/checks/check_import_boundary_contracts.py)
  runs inside `python -m scripts.run.run_policy --mode full`
- WHEN the checker resolves candidate files through repo-backed listing and derives both violation
  classes from one parse pass per file
- THEN it MAY reuse those accelerators
- AND it MUST still scan every Python file under the configured import-boundary roots

#### Scenario: full mode reuses single-pass py36 compatibility analysis without narrowing scope

- GIVEN [`scripts/checks/check_py36_compat.py`](../../../scripts/checks/check_py36_compat.py)
  runs inside `python -m scripts.run.run_policy --mode full`
- WHEN the checker parses each file with Python 3.6 syntax rules once and derives compatibility
  findings from consolidated tree analysis
- THEN it MAY reuse those accelerators
- AND it MUST still evaluate every file in the configured py36 compatibility surface

#### Scenario: full mode reuses hint-gated compat import analysis without narrowing scope

- GIVEN [`scripts/checks/check_compat_imports.py`](../../../scripts/checks/check_compat_imports.py)
  runs inside `python -m scripts.run.run_policy --mode full`
- WHEN the checker skips files that lack compat-policy text hints, derives import and attribute
  violations from one main tree walk, and resolves inline `-c` payloads only when source text can
  contain them
- THEN it MAY reuse those accelerators
- AND it MUST still evaluate every file in the configured compat-import surface and preserve the
  existing violation set

#### Scenario: full mode keeps tracked repo-root startup hooks inside compat-import scope

- GIVEN [`scripts/checks/check_compat_imports.py`](../../../scripts/checks/check_compat_imports.py)
  runs inside `python -m scripts.run.run_policy --mode full`
- AND tracked repo-root startup hooks such as `repo_path_bootstrap.py`, `conftest.py`, or
  `sitecustomize.py` exist outside package source roots
- WHEN the checker resolves the compat-import surface through its configured extra paths
- THEN those startup hooks MUST remain inside the default compat-import scan scope
- AND the checker MUST preserve the same hint-gated analysis and existing violation behavior for
  that expanded surface

#### Scenario: full mode reuses cached MCP render-contract composition without narrowing scope

- GIVEN [`scripts/checks/check_mcp_render_contract.py`](../../../scripts/checks/check_mcp_render_contract.py)
  runs inside `python -m scripts.run.run_policy --mode full`
- WHEN the checker reuses one per-invocation render context with cached base-template,
  component-resource, profile-overlay, and merged-profile payloads plus preloaded target rules
- THEN it MAY reuse those accelerators
- AND it MUST still validate every configured catalog component, contract profile, and local-client
  adaptation outcome
- AND it MUST preserve the existing MCP render-contract finding set

### Requirement: Policy Runtime Propagates Resolved Changed Scope to Nested Checks

The repository MUST propagate the exact changed-only scope resolved by `run_policy` to nested checks
that consume the shared changed-files manifest contract, whether they resolve that scope through
`git_changed_files(root, base=None, head=None)` or through the manifest env itself, and MUST clear
inherited manifest scope when the active policy run requires repo-wide validation.

#### Scenario: SSOT metadata check reuses the resolved changed scope

- GIVEN a changed-only proof lane materializes a concrete changed-file scope
- AND [`scripts/checks/check_ssot_metadata.py`](../../../scripts/checks/check_ssot_metadata.py)
  runs without explicit markdown paths and without `--all`
- WHEN the checker resolves its targets
- THEN it MUST scan only changed governed SSOT markdown files
- AND it MUST ignore changed non-SSOT paths outside that governed markdown surface

### Requirement: Changed-Test Proof Subprocesses Isolate Hook Control Env

The repository MUST isolate hook-only environment controls from delegated changed-test subprocesses
and MUST use a managed short pytest temp root so Windows proof paths remain bounded.

#### Scenario: changed tests scrub hook-control env and use managed basetemp

- GIVEN `python -m scripts.run.run_changed_tests` is launched from a hook or policy runtime that
  already exports `DI_EFFECT_CHANGED_FILES_MANIFEST` or `DI_EFFECT_PRE_PUSH_*` control env vars
- WHEN it delegates to `python -m scripts.run.run_tests`
- THEN it MUST clear the manifest and hook-control env vars from the child test process
- AND it MUST preserve only test-runner env required by the selected proof surface, such as
  `DI_EFFECT_PROPERTY_TESTS`
- AND it MUST pass `--basetemp var/tmp/pytest` so the delegated pytest run uses the managed short
  temp root
  changed-only scope

### Requirement: Changed-Test Proof Prefers Precise Targets Before Fallback Scope

The repository MUST prefer exact mirrored tests and explicit impact-map companions before falling
back to coarse directory targets when `python -m scripts.run.run_changed_tests` resolves impacted
proof for changed files.

#### Scenario: exact mirrored script test suppresses generic fallback

- GIVEN [`scripts/run/run_changed_tests.py`](../../../scripts/run/run_changed_tests.py) changes
- AND the selector can resolve
  [`tests/unit/scripts/test_run_changed_tests.py`](../../../tests/unit/scripts/test_run_changed_tests.py)
- AND the impact map still defines a generic fallback for `scripts/**`
- WHEN impacted tests are collected
- THEN the selector MUST include the exact mirrored test file
- AND it MUST NOT include the generic [`tests/unit/scripts/`](../../../tests/unit/scripts/)
  fallback directory for that path

#### Scenario: explicit impact companions extend exact selection without reintroducing coarse scope

- GIVEN [`scripts/ops/bootstrap_agentic_team_workspace.py`](../../../scripts/ops/bootstrap_agentic_team_workspace.py)
  changes
- AND the selector can resolve
  [`tests/unit/scripts/test_bootstrap_agentic_team_workspace.py`](../../../tests/unit/scripts/test_bootstrap_agentic_team_workspace.py)
- AND the impact map declares additional stable companion tests for host resolution, port waits,
  and role matrix behavior
- WHEN impacted tests are collected
- THEN the selector MUST include both the exact mirrored test and the declared companion tests
- AND it MUST still suppress unrelated fallback directories for that path

#### Scenario: explicit package-to-script dependency suppresses package-wide fallback

- GIVEN
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_hardening_opportunity_engine.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_hardening_opportunity_engine.py)
  changes
- AND the impact map declares
  [`tests/unit/scripts/test_harden_collaboration.py`](../../../tests/unit/scripts/test_harden_collaboration.py)
  as the stable dependent proof
- WHEN impacted tests are collected
- THEN the selector MUST include that declared dependent proof
- AND it MUST NOT fall back to the whole
  [`tests/unit/di_effect_tooling/`](../../../tests/unit/di_effect_tooling/) package directory for
  that path

### Requirement: Universal Gate Handoff Proof Routing Stays Surface-Specific

The repository MUST keep `handoff-recovery-contract` in the compiled universal gate scoped to
handoff-specific scripts and handoff report or artifact surfaces, and MUST keep those scopes
aligned with the agent-neutral handoff defaults.

#### Scenario: generic collaboration-runtime config does not select handoff proof

- GIVEN commit-stage universal-gate routing for
  [`.config/tooling/agents/profiles/interactive.toml`](../../../.config/tooling/agents/profiles/interactive.toml)
- WHEN the plan is compiled
- THEN the path MAY still resolve to `collaboration-runtime`
- AND the plan MUST NOT include `handoff-recovery-contract`

#### Scenario: generic proof-fabric script does not select handoff proof

- GIVEN commit-stage universal-gate routing for
  [`scripts/checks/check_work_tracking_control_plane_lock.py`](../../../scripts/checks/check_work_tracking_control_plane_lock.py)
- WHEN the plan is compiled
- THEN the path MUST resolve to `proof-fabric`
- AND the plan MUST NOT include `handoff-recovery-contract`

#### Scenario: handoff-specific surfaces still select handoff proof

- GIVEN commit-stage universal-gate routing for
  [`scripts/checks/check_handoff_recovery_contract.py`](../../../scripts/checks/check_handoff_recovery_contract.py)
- OR a path under `var/reports/agent_session_handoffs/`
- OR a path under `var/artifacts/handoffs/`
- WHEN the plan is compiled
- THEN the plan MUST include `handoff-recovery-contract`
- AND stale coordination-runtime roots such as `var/tools/agents/` MUST NOT define handoff-proof
  scope

### Requirement: Collaboration Runtime Paths Select Dedicated Commit Proofs

The repository MUST route collaboration-runtime commit surfaces to dedicated proof leaves that match
their semantics instead of leaving those paths unproved or borrowing unrelated proofs.

#### Scenario: backend-neutral workflow surfaces select backend contract proof

- GIVEN commit-stage universal-gate routing for [`skills/README.md`](../../../skills/README.md)
- OR `skills/<skill>/agents/interface.yaml`
- OR [`rules/agents/coordination.md`](../../../rules/agents/coordination.md)
- OR [`AGENTS.md`](../../../AGENTS.md)
- WHEN the plan is compiled
- THEN the plan MUST include `agent-backend-contract`
- AND backend-neutral workflow surfaces MUST NOT rely on handoff or unrelated runtime proofs

#### Scenario: interactive collaboration profile selects execution-boundary proof

- GIVEN commit-stage universal-gate routing for
  [`.config/tooling/agents/profiles/interactive.toml`](../../../.config/tooling/agents/profiles/interactive.toml)
- OR [`.config/tooling/agents/profiles/unattended.toml`](../../../.config/tooling/agents/profiles/unattended.toml)
- OR [`.config/tooling/agents/git.toml`](../../../.config/tooling/agents/git.toml)
- OR [`.config/tooling/agents/git.unattended.toml`](../../../.config/tooling/agents/git.unattended.toml)
- WHEN the plan is compiled
- THEN the plan MUST include `execution-boundary`
- AND those profile paths MUST NOT be left without commit-stage proof routing

### Requirement: Universal Gate Supports Explicit Fast-Fail Execution

The repository-local universal gate MUST remain observe-only by default, MUST execute selected
proof-set commands only when an operator explicitly passes `--execute`, and MUST surface selected
governing principles in plan payloads and chronicle entries for both modes.

#### Scenario: plan and run chronicle entries retain selected principles

- GIVEN an operator runs `python -m scripts.run.run_universal_gate --stage commit system/pivots.toml`
- WHEN the universal gate compiles its observe-mode plan or appends run chronicle entries
- THEN the plan MUST include selected `principles` and `summary.principle_count`
- AND plan chronicle entries MUST record `principle_ids`
- AND run chronicle entries MUST record `principle_count` whether the gate stays observe-only or executes

### Requirement: Universal Gate Report Summarizes Execution Breakdown

The repository MUST provide a derived universal-gate summary report that aggregates existing
`kernel.chronicle` rows with `entry_kind = plan` and `entry_kind = run` into operator-readable
execution, routing, and tightening signals.

#### Scenario: report summarizes principle frequency and uniqueness

- GIVEN universal-gate plan chronicle entries record selected `principle_ids`
- WHEN `python -m scripts.maintenance.generate_universal_gate_report` builds the summary report
- THEN it MUST emit principle frequency rows and a unique principle count in JSON and Markdown
- AND the rendered report MUST expose the observed top principles without changing proof routing or
  verdicts

### Requirement: Governed CLI Reports Share Structured Section Payloads

Governed CLI report surfaces MUST preserve their canonical human-readable rendering while emitting
stable structured report metadata from the same section payload contract whenever the shared output
adapter carries machine-readable fields.

#### Scenario: check usage output keeps text and structured metadata aligned

- GIVEN a check script emits a usage/help report through `emit_check_usage(...)`
- WHEN the report is built
- THEN the rendered human-facing text MUST come from the shared section payload contract
- AND the emitted report metadata MUST include a stable report type, title, and section payloads

#### Scenario: check failure output keeps text and structured metadata aligned

- GIVEN a check script emits a failure report through `emit_check_failure_report(...)`
- WHEN the report is built from validation issues or remediation hints
- THEN the rendered human-facing text MUST come from the shared section payload contract
- AND the emitted report metadata MUST include `level = "error"`, `report_type = "check_failure"`,
  a stable report title, and structured section payloads

#### Scenario: MCP and resource reports reuse the same section payload contract

- GIVEN MCP CLI diagnostics or resource resolution commands emit human-facing reports
- WHEN those commands call the shared report adapter
- THEN they MUST reuse the shared section payload contract
- AND they MUST attach stable `report_sections` metadata instead of reconstructing sections from
  rendered text

#### Scenario: plain stream output stays human-readable

- GIVEN JSON logging is disabled
- WHEN `emit_report(...)` receives structured report metadata
- THEN the plain stream output MUST still emit only the canonical human-facing text
- AND the additional metadata MUST NOT be inlined into the human report body

### Requirement: Opportunity Learning Bundle Tunes Skill And Refactor Lanes

The proof lane MUST run opportunity learning through one bundled orchestration that tunes both
skill and refactor lanes, verifies fresh discovery and sync artifacts, and summarizes
skip/convergence outcomes before unattended execution is reported.

#### Scenario: unattended bundle uses canary skill sync

- GIVEN `run_opportunity_learning_tune` builds commands for the `unattended` profile
- WHEN it materializes the skill task sync step
- THEN it MUST call `sync_skill_evolution_tasks --apply --apply-mode canary --canary-create-limit 1`
- AND the bundle MUST still run the shared tuning and discovery steps before that sync

#### Scenario: stale discovery or sync reports fail the bundle

- GIVEN the bundle completes a discovery or skill-sync command
- WHEN the corresponding report is missing or older than the freshness window for that command run
- THEN the bundle MUST fail
- AND it MUST report whether the failing artifact was missing or stale

#### Scenario: bundle summary exposes refresh, preview, and skip buckets

- GIVEN a fresh skill sync report is available
- WHEN the bundle emits its terminal summary
- THEN it MUST surface planned actions, refreshed actions, preview actions, and top skip bucket
  summaries
- AND it MUST distinguish capacity, converged, and business skip buckets

#### Scenario: bundle summary surfaces already-open freshness visibility

- GIVEN a fresh skill sync report contains converged `already_open` skips
- WHEN the bundle emits operator-facing sync summaries
- THEN it MUST expose an `open_skips` summary that distinguishes `fresh_open`, `stale_open`, and
  unknown-age already-open skips
- AND the learning/runtime helper that interprets the sync report MUST preserve the same
  breakdown for downstream schedule and operator surfaces

### Requirement: Full Policy Mode Preserves Governed Full-Scan Semantics

The repository MUST preserve repo-wide semantics when it runs
`python -m scripts.run.run_policy --mode full`; every governed proof-lane step whose normative
contract is repo-wide MUST execute with repo-wide scope and MUST NOT silently degrade to
changed-only semantics.

#### Scenario: SSOT metadata root fallback becomes explicit advisory full scan

- GIVEN a repo-wide or catalog-style doc proof plan only has broad SSOT root targets rather than
  explicit markdown files
- WHEN it materializes the SSOT metadata step command
- THEN the lane MUST call `python -m scripts.checks.check_ssot_metadata --all`
- AND advisory full-scan planning MAY add `--warn-only` without redefining changed-only behavior

#### Scenario: changed-scope doc proof keeps explicit markdown targets

- GIVEN a changed-only doc proof plan resolves explicit governed SSOT markdown files
- WHEN it materializes the SSOT metadata step command
- THEN the lane MUST pass those markdown paths directly to the checker
- AND it MUST NOT replace that concrete changed scope with `--all`

#### Scenario: compatibility authority proof stays repo-wide in full mode

- GIVEN `scripts/checks/check_compat_capability_authority.py` runs inside
  `python -m scripts.run.run_policy --mode full`
- WHEN the lane materializes the governed full-mode policy steps
- THEN it MUST execute the check against its configured repo-wide scan roots
- AND it MUST NOT silently narrow that proof to changed-only files or one package-local scope

### Requirement: Local CI Pipeline Mirrors Hosted CI Validation Surfaces

The local CI pipeline MUST validate hosted CI definitions through a shared hosted-CI stage
that can cover GitHub and GitLab providers without thickening the pipeline entrypoint.

#### Scenario: local CI pipeline runs one shared hosted-CI stage

- GIVEN `scripts.run.run_ci_pipeline` builds its stage plan
- WHEN hosted CI validation is enabled
- THEN it MUST include one `hosted_ci_lint` stage
- AND that stage MUST call `scripts.maintenance.hosted_ci_validation`
- AND the downstream `pre_commit`, policy, and test stages MUST keep their existing order

#### Scenario: legacy skip flag remains accepted

- GIVEN an operator still passes `--skip-gitlab-ci-lint`
- WHEN `scripts.run.run_ci_pipeline` parses its CLI options
- THEN it MUST treat that flag as a compatibility alias for `--skip-hosted-ci-lint`
- AND the hosted-CI validation stage MUST be skipped

#### Scenario: shared hosted-CI validator can target one provider or both

- GIVEN `scripts.maintenance.hosted_ci_validation` runs
- WHEN the operator selects `--target github`, `--target gitlab`, or `--target all`
- THEN the validator MUST run only the selected provider validations
- AND GitLab validation MUST continue to reuse the focused GitLab helper layer

### Requirement: Hosted CI Governance Reuses One Canonical External Tool Catalog

Hosted-CI-adjacent governance surfaces MUST reuse one canonical external quality tool catalog
for mature tool metadata, target discovery, and provider execution posture.

#### Scenario: advisory and inventory surfaces share one tool catalog

- GIVEN advisory audits and quality inventory generation inspect mature external quality tools
- WHEN they build their plans or reports
- THEN they MUST reuse one canonical catalog for tool metadata and discovered targets
- AND GitHub workflows MUST remain governed through `actionlint`
- AND GitLab hosted validation MUST prefer `glab ci lint`
- AND `gitlab-ci-local` MAY remain available only as a local fallback surface

#### Scenario: inventory artifacts report external quality tool coverage

- GIVEN `scripts.generate.generate_quality_tool_inventory` builds its payload
- WHEN mature external quality tools are discovered
- THEN the inventory MUST include external quality tool counts and target counts
- AND it MUST render the discovered external quality tools in the generated Markdown artifact

#### Scenario: direct script entrypoints remain executable

- GIVEN an operator runs `python scripts/generate/generate_quality_tool_inventory.py --help`
  or another hosted-CI-adjacent script entrypoint that imports repo-local `scripts.*` modules
- WHEN the entrypoint initializes
- THEN it MUST bootstrap the repo-local import context before importing those script modules
- AND direct script execution MUST succeed without requiring package-style invocation

### Requirement: Proof Checks Reuse Single-Pass File Inventories Without Narrowing Scope

Proof-lane checks MUST reuse one prepared repo-relative file inventory, one single-pass text scan,
or one archive snapshot across fast and full policy modes when the acceleration preserves the
existing candidate scope, allowed-file exemptions, and emitted finding set.

#### Scenario: config-layout literal checks reuse one Python-source inventory

- GIVEN [`scripts/checks/check_config_layout.py`](../../../scripts/checks/check_config_layout.py)
  runs in a proof lane
- WHEN it validates runtime-env path literals and governed artifact path literals
- THEN it MUST scan each candidate Python file at most once per invocation for those literal
  families
- AND it MUST still enforce every literal-policy family against the same candidate set and
  allowed-file exemptions

#### Scenario: section-governance reuses normalized repo-relative candidates

- GIVEN [`scripts/checks/check_section_governance.py`](../../../scripts/checks/check_section_governance.py)
  runs in changed-only or full-scan mode
- WHEN it resolves tracked candidates before policy filtering
- THEN it MUST reuse one normalized repo-relative candidate inventory instead of repeatedly
  realpath-normalizing the same files for unchanged decisions
- AND it MUST still evaluate every candidate file selected by the governance policy

#### Scenario: OpenSpec archive layout planning reuses one archive snapshot

- GIVEN `python -m scripts.maintenance.normalize_openspec_archive_layout --check` runs in a proof
  lane
- WHEN it plans migrations, task synchronization, reference rewrites, redirect cleanup, bucket
  cleanup, and archive-directory renames
- THEN it MUST reuse one read-only archive snapshot rather than rescanning archive markdown
  separately per subplanner
- AND it MUST preserve the same cleanup verdict and planned actions

### Requirement: Section-Governance CLI Config Surfaces Stay Distinct

The `scripts/checks/check_section_governance.py` proof-lane entrypoint MUST keep the shared CLI
runtime-config surface distinct from the section-governance policy-config surface so direct help
rendering, direct invocation, and proof-lane composition remain warning-free and unambiguous.

#### Scenario: help renders shared and policy config flags without collision

- GIVEN an operator runs `python -m scripts.checks.check_section_governance --help`
- WHEN the command registers shared CLI adapter options and section-governance business options
- THEN it MUST expose the shared runtime-config flag on `--config`
- AND it MUST expose the section-governance policy path on a distinct flag
- AND help rendering MUST complete without duplicate-parameter warnings

#### Scenario: policy lane keeps the shared config contract intact

- GIVEN `python -m scripts.run.run_policy --mode fast --changed-only` materializes the
  `check_section_governance` step
- WHEN the proof lane composes the script through the shared CLI adapter
- THEN the step MUST preserve the shared `--config` runtime meaning
- AND script-local policy path selection MUST remain available through the dedicated policy flag
- AND the proof step MUST compose cleanly with the governed CLI framework surface

### Requirement: Serial Hook Shadow Runtime Avoids Wrapper Python Startup

Serial Docker-backed hook shadow execution MUST use a direct host-side runtime adapter when the
caller already runs inside a host Python hook process, while preserving the retained CLI/manual
shadow entrypoint for non-hook callers.

#### Scenario: pre-commit dispatches one serial Docker shadow command directly

- GIVEN `.githooks/pre-commit` already runs inside a host Python process
- AND it needs to execute one Docker-backed shadow command with streamed output and index-lock retry
- WHEN the hook dispatches that serial shadow lane
- THEN it MUST call the host-side shadow runtime directly instead of spawning
  `python -m scripts.run.run_docker_shadow_exec`
- AND it MUST preserve shadow-root reuse, sync-back behavior, and captured stdout semantics for
  autofix retry decisions

#### Scenario: shared shadow lifecycle uses the same direct runtime

- GIVEN `.githooks/pre-commit` or `.githooks/pre-push` prepares or cleans one reusable shadow root
  for a serial batch
- WHEN the hook performs the lifecycle action
- THEN it MUST call the host-side shadow runtime directly
- AND the shared lifecycle helper MUST stay decoupled from CLI wrapper command construction

#### Scenario: parallel capture lanes retain the wrapper boundary when needed

- GIVEN `.githooks/pre-push` runs parallel Docker-backed template checks with isolated captured output
- WHEN the hook executes those parallel workers
- THEN it MAY keep the existing wrapper-command path for deterministic capture isolation
- AND the serial direct-runtime optimization MUST NOT weaken proof coverage or alter operator-visible results

### Requirement: Hosted OpenSpec Smoke Uses A Repo-Bootstrapped Entrypoint

Hosted proof lanes that run OpenSpec-sensitive MCP smoke MUST invoke one repository-owned wrapper
that bootstraps repo paths before delegating to the canonical MCP smoke command.

#### Scenario: GitHub Actions routes OpenSpec-sensitive smoke through the wrapper

- GIVEN the hosted GitHub Actions policy lane evaluates a diff that touches OpenSpec-sensitive paths
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST execute `python -m scripts.run.run_mcp_smoke --use-ai-config --servers openspec`
- AND the hosted YAML MUST keep the smoke step diff-scoped

#### Scenario: GitLab CI routes OpenSpec-sensitive smoke through the wrapper

- GIVEN the hosted GitLab policy lane evaluates a diff that touches OpenSpec-sensitive paths
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST execute `python -m scripts.run.run_mcp_smoke --use-ai-config --servers openspec`
- AND the hosted YAML MUST keep the smoke step diff-scoped

#### Scenario: Non-OpenSpec diffs skip hosted smoke

- GIVEN the hosted policy lane evaluates a diff that does not touch OpenSpec-sensitive paths
- WHEN the policy lane runs
- THEN the OpenSpec MCP smoke step MUST skip
- AND the hosted proof lane MUST continue through the remaining policy steps

### Requirement: Hosted OpenSpec Smoke Prepares Repo-Local MCP Runtime

Hosted proof lanes that run OpenSpec-sensitive MCP smoke MUST prepare the repo-local MCP runtime by
syncing the repo-local MCP config, ensuring the MCP venv, and invoking smoke against the tracked
repo-local MCP config file.

#### Scenario: GitHub Actions prepares repo-local MCP runtime before hosted smoke

- GIVEN the hosted GitHub Actions policy lane evaluates an OpenSpec-sensitive diff
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST run `python -m scripts.sync.sync_local_mcp_config --ensure-venv`
- AND it MUST run `python -m scripts.run.run_mcp_smoke --mcp-config .ai/mcp/mcp.json --ensure-venv --servers openspec`

#### Scenario: GitLab CI prepares repo-local MCP runtime before hosted smoke

- GIVEN the hosted GitLab policy lane evaluates an OpenSpec-sensitive diff
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST run `python -m scripts.sync.sync_local_mcp_config --ensure-venv`
- AND it MUST run `python -m scripts.run.run_mcp_smoke --mcp-config .ai/mcp/mcp.json --ensure-venv --servers openspec`

#### Scenario: Non-OpenSpec diffs do not force MCP runtime preparation

- GIVEN the hosted policy lane evaluates a diff outside the OpenSpec-sensitive scope
- WHEN the hosted policy lane runs
- THEN the repo-local MCP config sync and hosted smoke preparation MUST skip with the smoke step
- AND the remaining hosted proof lane MUST continue normally

### Requirement: Release Promotion Lanes Enforce Integration Sources

Hosted merge-request and pull-request proof lanes targeting protected release branches MUST accept
only tracked integration branches as promotion sources, MUST normalize provider branch refs before
evaluation, and MUST skip cleanly for targets outside the managed release-promotion scope.

#### Scenario: hosted release promotion accepts dev as the source

- GIVEN hosted CI evaluates a merge or pull request targeting `master`
- AND the source branch is `dev`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST pass
- AND the proof lane MUST preserve the promotion path `dev -> master`

#### Scenario: normalized hosted refs still count as integration branches

- GIVEN hosted CI evaluates a pull request targeting `origin/master`
- AND the source branch is `refs/heads/dev`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST normalize those refs before evaluation
- AND the proof lane MUST still accept the promotion path `dev -> master`

#### Scenario: hosted release promotion rejects task branches

- GIVEN hosted CI evaluates a merge or pull request targeting `master`
- AND the source branch is `task/example-fix`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST fail
- AND the failure MUST direct operators to merge the task branch into `dev` first

#### Scenario: targets outside managed promotion scope remain skipped

- GIVEN hosted CI evaluates a merge or pull request targeting `staging`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST skip
- AND release-promotion enforcement MUST remain limited to the tracked integration and release branches

### Requirement: Hosted GitLab Proof Lanes Stay Within Runner-Safe Validation Scope

Hosted GitLab proof lanes MUST bootstrap the validation inputs they depend on, constrain change-
scoped documentation proof to changed docs, and avoid auto-selecting GitLab validator backends that
are not CI-safe in the hosted runner environment.

#### Scenario: hosted GitLab policy lane prepares shared validation inputs and artifact paths

- GIVEN the hosted GitLab policy lane runs the shared policy entrypoint on a Linux runner
- WHEN the lane prepares its proof inputs before policy execution
- THEN it MUST seed the declared policy artifact directories so artifact publication remains stable
  even when optional generators skip output
- AND it MUST install `actionlint` before shared hosted-CI validation can lint GitHub workflows

#### Scenario: hosted documentation proof lanes stay within the CI diff scope

- GIVEN a hosted GitLab documentation proof lane runs outside scheduled full-audit pipelines
- WHEN the lane resolves the provider base/head refs for the current branch or merge request
- THEN it MUST pass only the changed Markdown and reStructuredText paths into the repository doc
  checks
- AND it MUST keep scheduled documentation audits on the full repository scope
- AND it MUST NOT fail only because of unrelated documentation baseline debt outside the resolved
  diff scope

#### Scenario: hosted GitLab validation only auto-selects CI-safe validator backends

- GIVEN a hosted proof-lane validation step runs GitLab CI definition checks with `validator=auto`
- AND API-backed `glab` validation is unavailable or unusable in that environment
- AND the remaining fallback is the Docker-backed `gitlab-ci-local` emulator
- WHEN the hosted runner cannot execute Docker-backed GitLab validation safely
- THEN auto-selection MUST NOT choose `gitlab-ci-local`
- AND the hosted validation entrypoint MUST emit an explicit skip instead of failing only because
  no CI-safe GitLab validator backend is available

### Requirement: Hosted GitLab Proof Lanes Bootstrap Git For Git-Aware Steps

Hosted GitLab proof lanes that run on slim Linux images MUST ensure `git` exists before any
git-aware proof step resolves commit metadata or diffs.

#### Scenario: slim GitLab images install git before git-aware proof steps

- GIVEN the hosted GitLab proof-lane template runs on a Linux image that does not already provide
  `git`
- AND later proof steps resolve commit metadata or changed scopes with git commands
- WHEN the shared GitLab `before_script` bootstraps the job
- THEN it MUST install `git` through the available Linux package manager before those proof steps
  run

#### Scenario: images that already provide git avoid redundant bootstrap

- GIVEN the hosted GitLab proof-lane template runs on a Linux image that already provides `git`
- WHEN the shared GitLab `before_script` bootstraps the job
- THEN it MUST leave the existing `git` binary in place
- AND the proof lane MUST continue without reinstalling the package

### Requirement: Hosted Hook-Backed Proof Lanes Bootstrap Pre-Commit Explicitly

Hosted proof lanes that invoke `python -m pre_commit` MUST install the `pre-commit` package in the
job runtime before those hook-backed commands execute.

#### Scenario: hosted GitHub hook-backed proof lanes install pre-commit first

- GIVEN hosted GitHub `gitleaks` or `precommit` jobs run on a fresh runner
- WHEN the job prepares the hook-backed proof commands
- THEN it MUST install `pre-commit` explicitly before invoking `python -m pre_commit`
- AND the lane MUST NOT rely only on transitive dependency presence from the base environment

#### Scenario: hosted GitLab hook-backed proof lanes install pre-commit first

- GIVEN hosted GitLab `gitleaks` or `precommit` jobs run on a slim Linux image
- WHEN the job prepares the hook-backed proof commands
- THEN it MUST install `pre-commit` explicitly before invoking `python -m pre_commit`
- AND the install MUST remain scoped to the hosted runner environment

### Requirement: Pipeline-Spec Proof Checks Bootstrap Repo Imports Before Reporting

Pipeline-spec validation entrypoints MUST finish repository bootstrap before importing repo-local
reporting helpers that depend on repository Python path setup.

#### Scenario: direct file-path execution defers reporting imports until after bootstrap

- GIVEN `scripts/checks/check_pipeline_specs.py` is loaded directly from its file path in a Python
  process without repository `PYTHONPATH`
- WHEN the module later runs its validation entrypoint
- THEN repository bootstrap MUST complete before repo-local reporting helpers are imported
- AND the module MUST remain loadable without import-time repository path failures

### Requirement: Hosted Precommit And Raw Gitleaks Proof Lanes Stay Within The CI Diff Scope

Hosted `precommit` and raw `gitleaks` proof lanes MUST resolve provider base/head refs and restrict
their proof scope to the current CI diff instead of the whole repository.

#### Scenario: hosted precommit lanes build one changed-files manifest for the CI diff

- GIVEN a hosted GitHub or GitLab `precommit` job runs for a branch, pull request, or merge request
- WHEN the job resolves the provider base/head refs for that CI context
- THEN it MUST build one changed-files manifest from the resolved diff, falling back to the current
  commit when the base ref is unavailable
- AND it MUST run the repository scoped fast pre-commit entrypoint with that manifest instead of a
  whole-repository `pre_commit --all-files` lane

#### Scenario: hosted raw gitleaks lanes scan only the resolved commit range

- GIVEN a hosted GitHub or GitLab raw `gitleaks` binary scan runs for a branch, pull request, or
  merge request
- WHEN the job resolves the provider base/head refs for that CI context
- THEN the raw binary scan MUST use `--source . --log-opts` over the resolved commit range
- AND it MUST fall back to the current commit when the base ref is unavailable
- AND the lane MUST NOT fail only because of unrelated whole-repository baseline debt outside the
  resolved diff

### Requirement: Compatibility Proofs Preserve Optional-Backend Failure Signals

Compatibility proofs MUST keep optional-backend import failures and legacy export checks observable
on supported runtime surfaces.

#### Scenario: explicit backend selection raises deterministic import failures

- GIVEN compat validation requests the `immutables` or `pyrsistent` map backend explicitly
- WHEN the backend dependency is unavailable
- THEN the compat helper MUST raise `ImportError` from the backend load path
- AND the failure MUST remain interceptable through the standard import hook path used by the
  proof

#### Scenario: legacy export checks remain importable on wrapper surfaces

- GIVEN proof lanes or tests import compatibility names from runtime wrapper modules
- WHEN the underlying helpers move to narrower modules
- THEN those legacy names MUST remain importable from the wrapper surfaces
- AND validation MUST not need to retarget deeper private modules just to observe the supported
  contract

### Requirement: Hook Entry Points Reuse Shared Primary Worktree Guard Runners

Git hook entrypoints that enforce primary-worktree invariants MUST launch those guard modules
through one shared hook runner so commit and push stages keep the same invocation contract.

#### Scenario: pre-commit reuses the shared branch and mutation guard runner

- GIVEN the local `pre-commit` hook validates primary-worktree invariants
- WHEN it launches the branch and mutation guard modules
- THEN it MUST route both launches through the shared hook guard helper
- AND non-zero guard exit codes MUST still stop commit creation

#### Scenario: pre-push reuses the shared branch and mutation guard runner

- GIVEN the local `pre-push` hook validates primary-worktree invariants before dispatching proof steps
- WHEN it launches the branch guard module and the branch guard succeeds
- THEN it MUST route the subsequent mutation guard launch through the shared hook guard helper
- AND non-zero mutation-guard exit codes MUST still stop the push before semantic checks start

#### Scenario: pre-push short-circuits when the branch guard fails

- GIVEN the local `pre-push` hook validates primary-worktree invariants
- WHEN the shared branch guard returns a non-zero status
- THEN the hook MUST stop immediately
- AND it MUST NOT launch the shared mutation guard runner for that push attempt

### Requirement: Opportunity Sync Reuses Existing Open Tasks Safely

Opportunity sync planners MUST converge on existing open tasks by refreshing material contract
drift, skipping unchanged open tasks, and downgrading unsafe mutation requests to dry-run.

#### Scenario: open task drift plans refresh instead of duplicate create

- GIVEN an open task already exists for one opportunity
- AND its material contract fields differ from the current generated task spec
- WHEN the planner evaluates the opportunity
- THEN it MUST plan a `refresh` operation
- AND the planned action MUST record the changed `refresh_fields`

#### Scenario: unchanged open task is classified as converged

- GIVEN an open task already exists and matches the current generated task spec
- WHEN the planner evaluates the opportunity
- THEN it MUST skip duplicate creation with reason `already_open`
- AND downstream skill-opportunity runtime MUST classify that reason as a converged skip rather
  than a learning sample

#### Scenario: preview actions stay neutral in dry-run feedback

- GIVEN opportunity sync runs without effective apply
- WHEN it emits preview actions
- THEN preview action status MUST be `planned`
- AND downstream runtime MUST count those actions as preview-only feedback

#### Scenario: degraded provider state downgrades apply to dry-run

- GIVEN `--apply` was requested for opportunity sync
- AND provider operations are unsupported or state bootstrap returned `state_error_*` metadata
- WHEN the planner materializes execution mode
- THEN it MUST downgrade the run to dry-run
- AND the report MUST preserve the downgrade reason instead of mutating through an unsafe provider
  state

### Requirement: Fast Governance Artifacts Stay Actionable

The repository MUST require generated workflow and handoff proof artifacts to carry actionable
evidence references and remediation steps before fast governance lanes can treat them as valid
proof.

#### Scenario: agentic workflow summary requires tracked evidence and next steps

- GIVEN `scripts.run.run_agentic_workflow` writes one summary artifact
- WHEN `scripts.checks.check_agentic_workflow_summary_contract` validates that artifact
- THEN the summary MUST include the tracked required-reading set
- AND it MUST include non-empty `evidence_refs` and `next_steps` fields
- AND each referenced evidence file MUST resolve inside the evidence directory

#### Scenario: latest handoff contract requires batch-relative evidence and remediation guidance

- GIVEN `scripts.maintenance.generate_handoff_recovery_contract` writes one contract for the latest
  handoff batch
- WHEN `scripts.checks.check_handoff_recovery_contract` validates that contract
- THEN the contract MUST include non-empty `next_steps`
- AND any listed `evidence_refs` MUST be unique batch-relative file paths
- AND the checker MUST fail when the batch path or an evidence reference does not resolve

#### Scenario: empty handoff state still produces actionable guidance

- GIVEN no handoff batches exist under the tracked handoff root
- WHEN `scripts.maintenance.generate_handoff_recovery_contract` writes the empty-state contract
- THEN the contract MAY emit empty `evidence_refs`
- AND it MUST still emit non-empty `next_steps` that explain how to create the first handoff batch

### Requirement: Fast Governance Lanes Keep Structural Contracts Synchronized

The repository MUST expose dedicated fast-lane checks for structural repo and doc contracts, and it
MUST fail fast when generated governance surfaces drift from their canonical sources.

#### Scenario: changed-only fast policy includes structural governance checks

- GIVEN `python -m scripts.run.run_policy --mode fast --changed-only` touches repo-root or agent
  guidance surfaces
- WHEN the repo-structure proof lane is compiled
- THEN it MUST include dedicated repo-root layout and agent-guide contract checks
- AND those checks MUST run as proof surfaces instead of remaining narrative guidance only

#### Scenario: fast doc checks fail on stale generated registry or auto-block surfaces

- GIVEN changed markdown touches governed docs such as `framework-overview.md` or registry views
- WHEN `python -m scripts.run.run_doc_checks_fast` executes
- THEN it MUST run generated registry-sync and auto-block freshness checks
- AND the lane MUST fail until those generated surfaces are synchronized

#### Scenario: config-layout proof stays stable under Windows-local path constraints

- GIVEN config-layout proof validates SSOT-module allowlist exemptions on Windows
- WHEN the proof materializes temporary local fixtures for those allowed modules
- THEN the fixture strategy MUST avoid path-length false failures
- AND the proof MUST preserve the same allowlist contract instead of weakening policy coverage

### Requirement: Full Policy Pydoclint Reuses Available Diff Scope

`run_policy` MUST reuse available changed-file scope for the `pydoclint` policy
step and MUST NOT fall back to repo-wide docstring lint when the current
worktree diff is known and contains no eligible Python targets.

#### Scenario: full policy with docs-only diff skips pydoclint

- GIVEN `python -m scripts.run.run_policy --mode full` resolves changed files
  for the current worktree
- AND the resolved diff contains only non-Python changes such as docs or config
  files
- WHEN the policy step graph is assembled
- THEN `Check pydoclint` MUST NOT be emitted
- AND the proof lane MUST NOT widen to repo-wide `pydoclint` solely because no
  eligible Python targets were touched

#### Scenario: unavailable diff keeps full-scope fallback available

- GIVEN the policy lane cannot resolve changed files for the current worktree
- WHEN the `pydoclint` step is assembled
- THEN the lane MAY keep the standalone full-scope fallback path
- AND proof closure MUST still prefer running the gate over silently skipping it

### Requirement: Hosted GitLab Arm64 Proof Lanes Bootstrap Repo-Local Tooling

Hosted GitLab proof lanes that run on clean arm64 Linux runners MUST bootstrap the repo-local
tooling they depend on through tracked repository surfaces instead of assuming preinstalled x64
assets or preexisting global binaries.

#### Scenario: hosted GitLab precommit lane installs arm64-compatible Taplo through tracked bootstrap

- GIVEN a hosted GitLab `precommit` job runs on a clean arm64 Linux runner
- WHEN the lane prepares Taplo-backed hooks and other repo-local proof tools
- THEN it MUST install runner-compatible binaries into the tracked repo-local tool paths consumed by
  the hooks
- AND it MUST NOT depend on x64-only release asset names or preexisting global Taplo binaries

#### Scenario: generated GitLab pipeline preserves the tracked arm64 bootstrap contract

- GIVEN `.config/ci/gitlab-ci.yml.template` changes hosted arm64 proof bootstrap commands
- WHEN the generated `.gitlab-ci.yml` is refreshed from the tracked template
- THEN the generated pipeline MUST preserve the same repo-local bootstrap contract for the hosted
  proof lanes
- AND hosted proof execution MUST remain reproducible from repository state alone

### Requirement: Hosted Policy Proof Treats Optional Runtime Artifacts As Empty-State Inputs

Hosted policy proof on clean runners MUST treat default runtime-only repo ontology and handoff
recovery artifacts as optional empty-state inputs when their upstream runtime sources do not exist,
while still failing when populated source state produces missing or stale generated outputs.

#### Scenario: clean runner skips missing default repo ontology artifact when runtime source is absent

- GIVEN the hosted policy lane evaluates repo ontology proof on a clean checkout
- AND no runtime repo ontology source snapshot exists for the default compiled-view input
- WHEN the checker validates the compiled repo ontology view
- THEN a missing default runtime artifact MUST be treated as empty-state input
- AND the proof lane MUST NOT fail only because that default artifact is absent

#### Scenario: clean runner skips missing handoff recovery contract when no batches exist

- GIVEN no handoff batches exist under the tracked handoff root
- WHEN the hosted policy lane validates the default handoff recovery contract location
- THEN a missing default recovery contract MUST be treated as empty-state input
- AND the proof lane MUST NOT fail only because no contract has been generated yet

#### Scenario: populated runtime state still requires synchronized generated outputs

- GIVEN repo ontology source inputs or handoff batches exist under their tracked runtime roots
- WHEN the hosted policy lane validates the corresponding generated default outputs
- THEN the proof lane MUST fail if the generated artifact is missing or inconsistent with the live
  runtime state
- AND the empty-state allowance MUST NOT weaken populated-state drift detection

### Requirement: Parity Verification

The system MUST provide a 'ParityHarness' capable of comparing step-level outputs between different runner implementations.

#### Scenario: Golden Pipeline Parity

- Given a validated golden pipeline spec
- When executed through both legacy and IR-first runners
- Then all step results MUST be bit-for-bit identical.

### Requirement: Mandatory Meta-Thinking Self-Repair Cycle

Repository policy gates MUST include a mandatory Meta-Thinking self-repair cycle. Meta-Thinking health scores MUST be reflected in the final policy run status.

#### Scenario: Meta-Thinking Health Gate

- GIVEN a clean repository state
- WHEN `run_policy` executes the Meta-Thinking step
- THEN it MUST return 100% health
- AND permit the transition

### Requirement: Local and hosted fast CI share one bootstrap contract

The fast CI contract MUST install the same required Python/runtime tooling before quality gates run, regardless of whether the gate is invoked directly or through the local GitLab emulator.

#### Scenario: GitLab emulator bootstrap matches primary fast CI bootstrap

- **WHEN** the local GitLab emulator runs the `ci_fast` job in a clean Python container
- **THEN** it installs the canonical fast-gate Python requirements before `scripts.run.run_ci_pipeline --mode fast`
- **AND** the job does not fail during early imports because required runtime packages are missing

### Requirement: GitLab validator backend selection is environment-resilient

GitLab CI validation MUST prefer a working backend and avoid selecting `glab` when host configuration drift makes that backend unusable for the current repository.

#### Scenario: `GITLAB_HOST` mismatches the repo remote host

- **GIVEN** `GITLAB_HOST` does not match the repository's configured remote host for GitLab validation
- **WHEN** the validator backend is `auto`
- **THEN** `glab` is treated as unusable for this run
- **AND** validation falls back to another available backend instead of failing with a spurious hosted-auth error

### Requirement: GitLab And Local Fast Proof Lanes Converge On The Maintained Runtime Slice

Hosted GitLab and local fast proof lanes MUST execute the same maintained Python runtime matrix,
MUST install the authoritative development dependency manifest for that slice, and MUST keep the
universal-gate mirror enabled by default so local and remote proof stay behaviorally aligned.

#### Scenario: hosted and local matrices only advertise supported Python minors

- GIVEN the repository publishes hosted GitLab and local matrix proof lanes
- WHEN those lanes declare their Python runtime coverage
- THEN both surfaces MUST cover the supported Python 3.6-3.13 slice
- AND tracked supported older minors MUST NOT be omitted from the matrix declarations

#### Scenario: compat backport-missing probes tolerate parent imports without fromlist payloads

- GIVEN the compatibility proof lane simulates missing stdlib backports across the supported Python
  3.6-3.13 matrix
- WHEN one intercepted parent-module import arrives without a populated `fromlist`
- THEN the proof harness MUST treat that missing `fromlist` as empty instead of raising
  `TypeError`
- AND the proof harness MUST also intercept missing-backport fallbacks resolved through
  `importlib.import_module`
- AND reload-based compat coverage probes MUST honor the same missing-backport interception path
- AND the matrix MUST keep asserting the intended missing-backport `ImportError` path

#### Scenario: fast proof bootstrap uses the authoritative dev requirements manifest

- GIVEN a hosted GitLab or local fast proof lane provisions Python dependencies for the changed
  proof slice
- WHEN the lane chooses its tracked development dependency source
- THEN it MUST install from `.config/requirements/requirements-dev.txt`
- AND it MUST NOT prefer a dev lockfile that omits required direct dependencies for the slice

#### Scenario: local pre-push mirror keeps the universal gate blocking by default

- GIVEN a developer runs the local pre-push proof mirror with default settings
- WHEN the mirror builds its semantic proof steps
- THEN the universal gate MUST remain enabled unless the operator explicitly disables it through the
  tracked override surface
- AND the local proof expectation MUST stay aligned with the hosted semantic gate contract

#### Scenario: hosted CI unit proof isolates default universal-gate step semantics from env overrides

- GIVEN hosted CI can export `DI_EFFECT_UNIVERSAL_GATE_MIRROR_ENFORCE=1` to validate blocking
  universal-gate behavior
- WHEN unit tests assert the default `scripts.run.run_ci_pipeline._build_steps()` layout
- THEN those default-layout tests MUST clear the enforcement env so they keep asserting the
  observe-only baseline semantics
- AND explicit enforcement behavior MUST remain covered by a dedicated env-driven test

#### Scenario: changed-scope proof commands inherit the compiled file manifest

- GIVEN the universal gate compiles one changed-path proof plan
- WHEN changed-scope proof commands execute from that plan
- THEN the compiled changed-file manifest MUST be passed through to those proof commands
- AND Python type proof MUST restrict package targets to directories that contain Python modules
  instead of expanding to Rust-only `src/` trees

#### Scenario: glab validation resolves the tracked repository explicitly

- GIVEN GitLab CI validation runs through `glab ci lint`
- AND the authenticated GitLab API host can differ from the SSH remote form by port or protocol
  details
- WHEN the validator builds the hosted lint command for the tracked repository
- THEN it MUST pass an explicit repository selector to `glab`
- AND validation MUST NOT fail solely because `GITLAB_HOST` and the git remote use different
  host/port normalization forms for the same repository

#### Scenario: hosted policy scopes shared hosted-CI validation to the changed providers

- GIVEN hosted GitLab `policy` proof runs a changed-only hosted-CI validation slice
- AND the changed files can touch GitHub workflow surfaces, GitLab pipeline surfaces, or shared
  hosted-CI runtime helpers
- WHEN the policy step materializes the shared `scripts.maintenance.hosted_ci_validation` command
- THEN it MUST scope `--target` to `github`, `gitlab`, or `all` according to the changed provider
  set instead of always forcing both providers
- AND GitHub-only bootstrap such as `actionlint` MUST run only when the selected provider set
  includes GitHub
- AND GitLab-only diffs MUST NOT fail solely because GitHub workflow tooling stayed intentionally
  out of scope

#### Scenario: doc auto blocks stay commit-stable without report identity

- GIVEN tracked documentation renders test-evidence auto blocks from a report summary
- AND the summary does not provide a stable report commit or dirty marker
- WHEN the formatter emits commit-tracked metadata into repository docs
- THEN it MUST render junit totals, coverage line-rate, and the end marker as `unknown`
  instead of copying local retained-report values or execution timestamps
- AND report commit and dirty markers MUST remain `unknown` until stable report identity exists
- AND repeated renders in different worktrees or hosts MUST keep the tracked auto block content
  stable

#### Scenario: hosted SSOT anchor proof falls back from legacy ssot root to the current layout

- GIVEN hosted or local docs proof still invokes anchor checks with the legacy `docs/ssot` root
- AND the repository now routes governed SSOT docs through the current domain-root layout under
  `docs/architecture`, `docs/guides`, `docs/adr`, `docs/dec`, and `docs/planning`
- WHEN anchor proof resolves a path-limited SSOT target or a broader current-layout scan
- THEN it MUST fall back to the owning current domain root when one root covers the selected path
- AND it MUST fall back to `docs` when the scan spans multiple current-layout roots
- AND the proof MUST NOT fail solely because the legacy `docs/ssot` directory is absent

#### Scenario: hosted Mermaid render injects root-safe browser flags only in root CI

- GIVEN the Mermaid render proof runs inside a hosted CI container as the root user
- WHEN the proof launches `mermaid-cli` to render tracked diagrams
- THEN it MUST pass a Puppeteer config that disables Chromium sandbox flags required by root
  containers
- AND that root-safe Puppeteer config MUST be emitted through the repository's canonical JSON file
  boundary helpers so local and hosted proof consume the same document shape
- AND non-root developer sessions MUST NOT receive that override by default

#### Scenario: local mypy proof ignores optional dependency stubs above the maintained baseline

- GIVEN local mypy proof runs against the maintained Python 3.6 baseline
- AND a developer workstation has optional third-party packages installed with newer-stub syntax
- WHEN repository modules import those optional namespaces only as runtime integration boundaries
- THEN local type proof MUST skip those third-party stub modules instead of parsing unsupported
  syntax from the local site-packages tree
- AND local proof MUST stay aligned with hosted CI rather than failing solely because the
  workstation has extra optional dependencies installed

#### Scenario: hosted CLI completion proof heals stale ignored runner residue

- GIVEN hosted CI checks CLI completion freshness under ignored `var/artifacts/completions`
  outputs
- AND the runner workspace can retain stale ignored completion files between job executions
- WHEN completion proof evaluates changed CLI targets in hosted CI
- THEN it MUST regenerate those ignored outputs instead of entering check-only mode against stale
  runner residue
- AND local non-CI sessions MAY continue using check-only mode when existing outputs are
  intentionally managed

#### Scenario: changed-scope mypy keeps script-only proof scoped to the touched files

- GIVEN changed-scope mypy proof targets only repository scripts or tests outside `packages/`
- WHEN it type-checks those targets
- THEN it MUST skip transitive import following into unrelated package modules
- AND the proof MUST report issues in the touched script/test targets without expanding into
  unrelated repository type debt
- AND touched repo-local MCP smoke/config wrappers plus their unit tests MUST remain type-clean
  under that script-only proof slice

#### Scenario: changed-scope type-fast proof keeps repo-local bootstrap and Temporal scripts typed

- GIVEN hosted `policy` or local fast proof compiles a changed-only `type-fast` slice for repo-local
  scripts
- AND the diff touches bootstrap or Temporal maintenance entrypoints outside `packages/`
- WHEN the proof type-checks those touched scripts on the maintained Python 3.6 baseline
- THEN payloads typed as `Dict[str, object]` MUST be narrowed before integer, list, or mapping
  operations consume their nested values
- AND optional Temporal SDK imports plus their fallback workflow shells MUST remain type-clean
  without requiring the SDK to be installed in the proof environment

#### Scenario: hosted RepoOS proof heals ignored var artifacts without masking tracked docs drift

- GIVEN hosted CI checks the RepoOS compiled view with JSON output under ignored `var/artifacts`
- AND the markdown summary remains a tracked repository document
- WHEN the hosted proof finds the ignored JSON artifact missing or stale in runner state
- THEN it MUST regenerate that ignored JSON artifact instead of failing solely on clean-runner or
  residue state
- AND it MUST continue failing if the tracked markdown summary drifts from the canonical render

#### Scenario: hosted handoff recovery proof regenerates ignored contract artifacts before validate

- GIVEN hosted CI validates the handoff recovery contract under ignored `var/artifacts/handoffs`
- WHEN the contract artifact is missing or stale in the runner workspace
- THEN the proof MUST regenerate that ignored contract artifact before validation
- AND validation MUST still fail if the regenerated contract does not satisfy the tracked schema
  and batch integrity rules

#### Scenario: hosted diff-aware MCP smoke skips unconfigured YouTrack compatibility runtime

- GIVEN hosted GitLab CI resolves diff-required MCP services for the changed proof slice
- AND the diff touches the compatibility YouTrack work-tracking surface
- WHEN the hosted runner has not configured `YOUTRACK_MCP_URL` and `YOUTRACK_MCP_AUTH_HEADER`
- THEN diff-aware MCP smoke MUST NOT escalate the hosted profile to require `youtrack`
- AND the runner MUST NOT probe the tracked repo-local localhost sample endpoint as if it were a
  hosted runtime
- AND hosted CI MUST treat derived `DI_EFFECT_YOUTRACK_*` values without explicit
  `YOUTRACK_MCP_*` variables as unconfigured for the `youtrack` smoke decision
- AND provider-specific hosted smoke MAY still run when the corresponding hosted `YOUTRACK_MCP_*`
  env is explicitly configured

#### Scenario: hosted openspec MCP smoke keeps enough cold-start budget for clean runners

- GIVEN hosted GitLab CI strengthens MCP smoke by executing the tracked `openspec` MCP tool
  against `list --json` instead of only bridge-status metadata
- AND a clean runner may need to bootstrap the `openspec` server plus a first-run
  `npx @fission-ai/openspec` fallback before that tool returns
- WHEN repo-local MCP runtime overrides define the hosted smoke timeout budget
- THEN the default per-server smoke timeout MUST leave headroom for clean-runner startup and tool
  execution instead of inheriting the thinner packaged bridge-status budget
- AND the `openspec` smoke tool call timeout MUST stay aligned with that larger hosted budget so
  the command does not fail solely because clean runners need one cold-start fetch

#### Scenario: diff-aware repo-local MCP profile escalation mirrors explicit hosted YouTrack gating

- GIVEN repo-local MCP config sync escalates profiles from diff-required services
- AND the diff touches the compatibility YouTrack work-tracking surface in hosted CI
- WHEN the runner only provides derived `DI_EFFECT_YOUTRACK_*` values without explicit
  `YOUTRACK_MCP_*`
- THEN diff-aware profile selection MUST keep the current profile instead of forcing the
  `agentic-team` YouTrack profile
- AND the repo-local MCP sync entrypoint MUST render that unchanged current profile for the same
  hosted diff-aware input
- AND explicit hosted `YOUTRACK_MCP_*` env MAY still escalate profile selection to
  `agentic-team`

#### Scenario: py36 result combinators keep sealed outcome narrowing type-only

- GIVEN the Python 3.6 compatibility proof executes `Result` combinators on sealed `Success` and
  `Failure` outcome types
- WHEN combinators narrow the success/failure branches for `apply`, `zip`, `zip_with`, `swap`, and
  `ensure`
- THEN the runtime implementation MUST NOT subscript `Success[...]`, `Failure[...]`, or
  `Result[...]` in a way that constructs new runtime generic specializations during those branches
- AND the proof MUST keep treating those narrowings as type-only hints so sealed outcome handling
  stays executable across the maintained Python 3.6-3.13 matrix

#### Scenario: hosted pydantic1 proof keeps shared CLI runtime deps compatible with dev tooling

- GIVEN the hosted `tests-pydantic1` proof installs `.config/requirements/requirements-dev.txt`
  before overlaying `.config/requirements/requirements-optional-pydantic1.lock`
- WHEN the optional pydantic1 lock resolves shared CLI runtime dependencies used by
  `scripts.run.run_tests`
- THEN that lock MUST preserve a `click` version compatible with the tracked `typer` runtime
  imported by the dev tooling slice
- AND the proof MUST NOT fail before pytest starts solely because the optional overlay downgraded
  shared CLI runtime packages below the maintained tooling compatibility floor

#### Scenario: hosted full-test lanes keep coverage artifacts without enforcing repo-wide fail-under

- GIVEN hosted GitHub or GitLab CI runs the default `tests` lane or optional pydantic test lanes
  through `python -m scripts.run.run_tests`
- AND the repository still publishes coverage artifacts from those lanes for downstream reporting
  and diff-coverage tooling
- WHEN those hosted full-test lanes execute against the current repository aggregate coverage state
- THEN they MUST keep coverage collection enabled so `coverage.xml` and related test artifacts are
  emitted
- AND they MUST disable repo-wide coverage fail-under enforcement at the lane command boundary
  instead of failing solely on aggregate repository coverage debt
- AND they MUST continue failing on actual pytest or dependency/runtime regressions in the tested
  suite

### Requirement: Hosted GitLab Policy-Proof Bootstrap Stays Repo-Local And Governance-Safe

Hosted GitLab `policy`, `precommit`, and `gitleaks` proof lanes that run on clean Linux runners MUST bootstrap repo-local runtime inputs through tracked repository surfaces and MUST keep transient runner residue outside repo-visible governance scans.

#### Scenario: hosted policy bootstrap installs unpublished repo packages from the local worktree

- GIVEN the hosted GitLab `policy` lane runs `python -m scripts.sync.sync_local_mcp_config --ensure-venv` on a clean runner
- WHEN the MCP runtime venv installs the tracked repo package set
- THEN the tracked runtime override MUST include every unpublished repo-local dependency required by
  `di-effect-tooling` and `di-effect-cli`
- AND the lane MUST resolve those dependencies from the local worktree instead of attempting to
  download unpublished packages from external indexes

#### Scenario: hosted precommit bootstrap keeps transient package caches outside repo-visible scans

- GIVEN the hosted GitLab `precommit` lane provisions pip or uv caches on a clean runner
- WHEN repo-root layout and governed Python scans evaluate the working tree
- THEN transient package caches MUST live under tracked generated-artifact paths rather than
  repo-root cache directories
- AND the lane MUST NOT fail only because third-party cache contents appear as repo-visible source
  inputs

#### Scenario: hosted gitleaks range scans honor tracked approved false positives narrowly

- GIVEN the hosted GitLab `gitleaks` lane scans the resolved commit range
- AND approved false positives are tracked in `.gitleaksignore`
- WHEN the scan encounters those exact approved fingerprints
- THEN it MUST suppress only the tracked fingerprints
- AND it MUST continue to fail on unapproved findings in the same commit range

#### Scenario: hosted MCP smoke translates repo-local diff flags into generic server selection

- GIVEN the hosted GitLab `policy` lane invokes `python -m scripts.run.run_mcp_smoke` with
  `--required-services-from-diff` and optional `--base` / `--head` arguments
- WHEN the wrapper resolves changed repository paths for the current proof slice
- THEN it MUST translate repo-local diff-scope flags into the generic
  `python -m di_effect_tooling.mcp smoke --servers ...` invocation surface
- AND it MUST NOT forward unsupported repo-local flags directly into the generic MCP CLI
- AND if the diff does not require any MCP-sensitive services, it MUST skip smoke successfully

#### Scenario: hosted evidence scope keeps MCP-core config coverage while excluding unconfigured YouTrack runtimes

- GIVEN changed paths include normalized tracked MCP config paths such as
  `config/tooling/mcp/runtime.toml`
- WHEN hosted proof resolves required MCP services from the git diff
- THEN it MUST require the `mcp-core` service expansion
- AND GIVEN the diff only touches `scripts/run/run_youtrack_admin_recovery.py`
- THEN hosted proof MUST NOT require live `youtrack` smoke solely because of that wrapper-only
  helper edit
- AND GIVEN hosted CI changed paths include tracked `youtrack` work-tracking surfaces
- AND the hosted environment does not provide explicit `YOUTRACK_MCP_URL` and
  `YOUTRACK_MCP_AUTH_HEADER`
- THEN hosted proof MUST skip live `youtrack` smoke and evidence requirements for that slice
- AND GIVEN the hosted environment does provide those explicit MCP env values
- THEN hosted proof MUST require recent `youtrack` evidence for the same changed scope

#### Scenario: hosted MCP evidence checker stays type-fast clean for changed-file proof

- GIVEN the hosted GitLab `policy` lane runs changed-file `python -m scripts.run.run_mypy`
- AND the changed scope includes `scripts/checks/check_mcp_service_invocations.py`
- WHEN `_parse_timestamp` normalizes MCP event timestamps through the compatibility datetime helper
- THEN the implementation MUST preserve an explicit `datetime` type through UTC normalization
- AND it MUST NOT rely on implicit `Any` propagation that would fail hosted `type-fast` proof

#### Scenario: hosted break-glass bypass only activates after explicit YouTrack MCP config

- GIVEN the hosted GitLab `policy` lane runs under CI provider env such as `GITLAB_CI=1`
- AND the changed scope only requires `youtrack`
- WHEN the environment does not provide explicit `YOUTRACK_MCP_URL` and
  `YOUTRACK_MCP_AUTH_HEADER`
- THEN hosted proof MUST skip before break-glass bypass handling for that slice
- AND GIVEN the same hosted proof does provide those explicit MCP env values
- AND `DI_EFFECT_ALLOW_MCP_SERVICE_BYPASS=1` with a non-empty bypass reason is set
- THEN the proof MAY emit the tracked bypass audit event and succeed for the missing `youtrack`
  evidence

### Requirement: GitLab Arm64 Legacy Compat Bootstrap Uses Tracked DuckDB Constraints

GitLab compatibility lane bootstrap MUST apply a tracked `duckdb` constraint overlay for Linux
arm64 Python 3.7 and 3.8 installs so cold caches resolve a wheel-backed release instead of
triggering an unbounded source build.

#### Scenario: arm64 legacy compat lane installs dev requirements

- GIVEN a GitLab `python-compat` job runs on a Linux `aarch64` or `arm64` runner
- AND `PYTHON_VERSION` is `3.7` or `3.8`
- WHEN the shared `before_script` installs `.config/requirements/requirements-dev.txt`
- THEN the install command MUST also apply the tracked
  `.config/requirements/requirements-gitlab-python-compat-aarch64.txt` constraints file
- AND the constrained install MUST keep the legacy compat lane on a wheel-backed `duckdb` release

#### Scenario: unaffected lanes keep default bootstrap behavior

- GIVEN the shared GitLab bootstrap runs on a non-arm64 runner or with `PYTHON_VERSION` outside
  `3.7` and `3.8`
- WHEN dev requirements install
- THEN the bootstrap MUST continue using the default requirements file without the legacy `duckdb`
  constraint overlay
- AND the rest of the compatibility matrix MUST remain enabled
