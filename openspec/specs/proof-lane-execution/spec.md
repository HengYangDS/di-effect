# Proof Lane Execution Specification

---

## Purpose

How proof lanes execute safely, batch work, and verify end-to-end operational flows.

---

## Requirements

### Requirement: Pipeline Spec Builder Registry Remains Importable

Pipeline spec proof policy MUST point at canonical importable builder callables.

#### Scenario: registered pipeline spec builders resolve to canonical callables

- GIVEN `.config/tooling/repo/pipeline_specs.toml` lists a pipeline spec builder
- WHEN the pipeline spec policy tests import the configured module and callable
- THEN each configured callable MUST exist and be callable
- AND stale callable names MUST be fixed in the registry instead of restored through alias wrappers

#### Scenario: feature-store pipeline spec registry follows the private support module

- GIVEN `.config/tooling/repo/pipeline_specs.toml` declares `stage5_feature_store_spec`
- WHEN pipeline spec policy imports the configured builder
- THEN the module MUST resolve to `examples.data_platform.feature_store._workflow.pipeline`
- AND the callable MUST remain `build_feature_store_spec`
- AND maintainers MUST update the registry when support package paths become private instead of
  preserving retired public-looking package aliases

### Requirement: Pre-commit Uses a Safe File-Scoped Fast Path

The repository pre-commit hook MUST prefer explicit file-scoped execution only when staged files do
not overlap unstaged working-tree edits, MUST narrow autofix-only retries to the auto-fixed file
set, and MUST default ordinary local commit traffic to a tracked fast-lane config with
host-preferred execution while preserving the canonical full config and Docker fallback for heavy
enforcement. When that fast-lane config is selected, the hook MUST keep hook-applied modification
detection scoped to the resolved file set instead of probing the entire repository diff surface.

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
- AND the fast-lane config MUST still remain the selected proof surface unless heavy enforcement is
  enabled

#### Scenario: Fast-lane runner avoids repository-wide diff probes

- GIVEN [`.githooks/pre-commit`](../../../.githooks/pre-commit) selects
  [`.pre-commit-fast.yaml`](../../../.pre-commit-fast.yaml)
- AND the hook has a resolved changed-file manifest for the current scope
- WHEN it dispatches the fast-lane pre-commit runner
- THEN hook-applied modification detection MUST be limited to the resolved scope files
- AND the runner MUST continue using pre-commit-managed hook environments and file selectors
- AND the canonical full config MUST remain on stock pre-commit orchestration semantics

#### Scenario: fast-lane execution-boundary selector mirrors the full lane

- GIVEN `.pre-commit-fast.yaml` carries the default fast-lane `check-execution-boundary` hook
- AND `.pre-commit-config.yaml` carries the canonical full-lane `check-execution-boundary` hook
- WHEN either selector is maintained
- THEN the fast-lane selector MUST match the canonical full-lane selector
- AND the selector MUST include the current control-plane unattended git policy path rather than
  retired agent tooling paths

#### Scenario: hosted CI retains shared proof-lane entry tokens

- GIVEN hosted GitHub and GitLab CI surfaces project the repository proof lanes
- AND `.config/tooling/repo/ci_template_consistency.toml` declares shared required CI tokens
- WHEN hosted CI templates or generated workflow files are maintained
- THEN CI runtime policy MUST fail when a shared hosted CI token is missing from any governed hosted
  surface
- AND the shared token set MUST include the fast pre-commit config invocation and policy profile
  invocation surfaces

#### Scenario: local justfile mypy recipes retain canonical non-daemon invocation

- GIVEN local justfile quality recipes provide `lint` and `type-check` proof lanes
- AND canonical pre-commit and policy mypy entrypoints use non-daemon mypy execution
- WHEN local quality recipes are maintained
- THEN each mypy quality recipe MUST invoke `di-effect repo check quality mypy --no-daemon`
- AND local proof-lane reproduction MUST NOT rely on target-count daemon-selection heuristics

#### Scenario: mypy quality lane surfaces runtime version drift

- GIVEN root dev requirements declare an exact mypy version pin
- WHEN the canonical mypy quality lane probes a selected Python interpreter
- THEN the lane MUST compare the interpreter's installed mypy version with the exact dev
  requirements pin
- AND version drift MUST be emitted as an advisory that identifies the selected interpreter,
  expected version, discovered version, and override path for remediation

#### Scenario: Ruff quality lane surfaces runtime version drift

- GIVEN root dev requirements declare an exact Ruff version pin
- WHEN the canonical Ruff quality lane runs through the current Python interpreter
- THEN the lane MUST compare the interpreter's installed Ruff package version with the exact dev
  requirements pin
- AND version drift MUST be emitted as a non-blocking advisory that identifies the interpreter,
  expected version, and discovered version

#### Scenario: Ruff quality lane exposes CI-native diagnostic formats

- GIVEN hosted CI systems can consume native Ruff diagnostic formats
- WHEN the canonical Ruff quality lane runs in check mode
- THEN the lane MUST expose Ruff output-format and output-file selection through the repository
  wrapper
- AND GitHub Actions and GitLab CI environments SHOULD automatically select their native Ruff
  annotation formats for check mode without affecting Ruff format checks
- AND requested output files MUST resolve under the repository root and create their parent artifact
  directories before invoking Ruff

#### Scenario: Ruff quality lane exposes check-mode rule and fix controls

- GIVEN proof lanes need to exercise Ruff rules that are not yet safe as blocking defaults
- WHEN the canonical Ruff quality lane runs in check mode
- THEN the repository wrapper MUST expose Ruff rule selector controls for `--select`,
  `--extend-select`, and `--ignore`
- AND the wrapper MUST expose `--exit-zero` for non-blocking diagnostic collection
- AND the wrapper MUST expose `--fix` and `--unsafe-fixes` as explicit check-mode fix controls
- AND those lint-only and fix controls MUST be rejected for Ruff format mode

#### Scenario: ty quality lane surfaces runtime version drift

- GIVEN root dev requirements declare an exact ty version pin
- WHEN the canonical ty quality lane resolves the ty executable
- THEN the lane MUST compare the executable's reported ty version with the exact dev requirements
  pin
- AND version drift MUST be emitted as a non-blocking advisory that identifies the executable,
  expected version, and discovered version

#### Scenario: pre-commit Ruff hooks retain dev-requirement pin parity

- GIVEN root dev requirements define the canonical Ruff executable version pin
- AND `.pre-commit-config.yaml` and `.pre-commit-fast.yaml` both invoke `ruff-pre-commit`
- WHEN Ruff versions are maintained
- THEN each Ruff pre-commit hook repository revision MUST match the canonical Ruff executable pin
- AND the full and fast pre-commit lanes MUST NOT carry independent Ruff hook revision drift

#### Scenario: Ruff quality policy rejects stale or invalid suppressions

- GIVEN Ruff suppressions are maintained in package, tool, hook, test, and bootstrap Python files
- WHEN the canonical Ruff lint rule set is maintained
- THEN `RUF100`, `RUF101`, `RUF102`, `RUF103`, and `RUF104` MUST be explicitly selected by the
  normal Ruff check lane
- AND stale, redirected, invalid, or unmatched Ruff suppressions MUST be fixed rather than left as
  audit noise

#### Scenario: Ruff quality policy enables modern and specialized families

- GIVEN the governed Python Ruff scope has no remaining findings for the selected modern and
  specialized families
- WHEN the canonical Ruff lint rule set is maintained
- THEN `ANN`, `ASYNC`, `EXE`, `flake8-future-annotations`, `LOG`, `PTH`, `SLOT`, `AIR`, `CPY`, `DJ`,
  `FAST`, `ICN`, `INT`, `NPY`, `PD`, `FIX`, `TD`, and `YTT` MUST be enabled for the governed Python
  Ruff scope
- AND existing findings from those families MUST be fixed rather than hidden by per-file ignores

#### Scenario: Ruff remains the sole Python lint and format owner

- GIVEN Python lint and format gates are maintained under the repository proof lanes
- WHEN `.config/lint/python` layout policy is evaluated
- THEN Ruff check and Ruff format MUST remain the blocking Python lint and format owners
- AND retired Flake8 configuration files such as `.config/lint/python/flake8.ini` MUST be rejected
  by config layout policy

#### Scenario: Ruff quality policy enables typing, quote, and logging-format families

- GIVEN the governed Python Ruff scope has no remaining findings for typing-stub, quote-style, and
  logging-format rule families
- WHEN the canonical Ruff lint rule set is maintained
- THEN `PYI`, `Q`, and `G` MUST be enabled for the governed Python Ruff scope
- AND Ruff quote lint configuration MUST match the canonical Ruff formatter inline quote style

#### Scenario: Ruff quality policy enables docstring and refurb families

- GIVEN the governed Python Ruff scope has no remaining findings for docstring-contract and Refurb
  modernization rule families
- WHEN the canonical Ruff lint rule set is maintained
- THEN `DOC` and `FURB` MUST be enabled for the governed Python Ruff scope
- AND existing findings from those families MUST be fixed rather than hidden by per-file ignores

#### Scenario: Ruff quality policy enables zero-debt exact rules

- GIVEN Ruff families still contain known debt or formatter-conflicting rules
- AND selected exact rules from those families have no remaining findings in the governed Python
  scope
- WHEN the canonical Ruff lint rule set is maintained
- THEN `COM818`, `FLY002`, `INP001`, `PERF101`, `PERF102`, `PERF203`, `PERF401`, `PERF402`,
  `PERF403`, `TC001`, `TC002`, `TC003`, `TC004`, `TC005`, `TC006`, `TC007`, `TC008`, and `TC010`
  MUST be explicitly selected by the normal Ruff check lane
- AND formatter-conflicting or type-checker-sensitive rules MUST remain outside the blocking lane
  until they have a validated migration path

#### Scenario: Ruff advisory policy tracks high-debt rule families

- GIVEN high-debt Ruff rules are useful for trend visibility but not ready to block publication
- WHEN strict quality audits run the policy-configured Ruff advisory mode
- THEN the audit MUST run the canonical Ruff wrapper with policy-selected high-debt rule selectors
- AND the audit MUST write a JSON diagnostics artifact for those advisory findings
- AND the audit MUST write a deterministic JSON summary artifact that groups advisory findings by
  rule, path root, and top file for trend comparison
- AND the summary MUST compare advisory findings against policy-configured total, rule, and
  path-root budgets
- AND advisory findings within budget MUST NOT fail the strict-audit command while budget
  regressions and infrastructure failures still fail the command

### Requirement: Changed-Only Hook Batches Respect Stable Package Boundaries

Changed-only Python hook execution MUST batch targets by a stable package boundary when it cannot
safely run on exact file arguments alone.

#### Scenario: Hook run spans multiple package files

- GIVEN a changed-only hook invocation with Python files from multiple packages
- WHEN target batches are computed
- THEN the batcher MUST group the files by `packages/<name>` boundaries
- AND the hook runtime avoids oversized single-process analysis graphs

### Requirement: Opportunity Sync Full-Chain Verification

Opportunity sync pipelines MUST be validated through a full collect->score->select->sync->verify
cycle that can complete in pure-local mode through `control_plane` without requiring GitLab or any
non-authoritative adapter readiness.

#### Scenario: auto provider resolves to ready control plane for local-first sync

- GIVEN `sync_skill_evolution_tasks` or `sync_refactor_opportunity_tasks` runs with
  `--work-provider auto`
- AND the local `control_plane` provider is ready
- WHEN provider resolution runs
- THEN the effective provider MUST be `control_plane`
- AND reports MUST record `work_provider_requested=auto`, `work_provider_resolution=auto_ready`, and
  `work_provider_resolution_reason=local_first_control_plane`

#### Scenario: explicit hosted provider override remains explicit

- GIVEN an operator passes `--work-provider gitlab` or another explicitly named adapter provider
- WHEN provider resolution runs
- THEN the effective provider MUST stay on the requested provider
- AND the report MUST record `work_provider_resolution=explicit`

### Requirement: Docker-Backed Hook Lanes Resolve Canonical Tools Env

Docker-backed git hook lanes MUST resolve the canonical repository tools env file before any Docker
Compose command needed to inspect, start, or execute the gate service.

#### Scenario: Local tools env overlay is available

- GIVEN `.config/env/tools/.env.tools.local` exists
- WHEN `pre-commit` or `pre-push` builds its Docker Compose command
- THEN the hook MUST pass that file as the compose env source
- AND the gate MUST use the tracked local overlay values for compose interpolation

#### Scenario: Tracked example defaults provide the fallback

- GIVEN `.config/env/tools/.env.tools.local` is absent
- AND [`.config/env/tools/.env.tools.example`](../../../.config/env/tools/.env.tools.example) exists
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

- GIVEN `di_effect_tooling.repo.autonomy.runtime.docker.shadow` materializes one shadow workspace
- AND the runtime can resolve the source git object directory for the active execution path
- WHEN it prepares the shadow repo metadata
- THEN it MAY omit `.git/objects/**` from the copied shadow snapshot
- AND it MUST write `.git/objects/info/alternates` so the shadow repo can still read the source
  object store
- AND git-aware proof commands inside the shadow repo MUST preserve the same observable repo
  behavior as the previous full-copy implementation

#### Scenario: shadow materialization falls back when alternates are unavailable

- GIVEN `di_effect_tooling.repo.autonomy.runtime.docker.shadow` cannot resolve the source git object
  directory
- WHEN it materializes the shadow workspace
- THEN it MUST fall back to copying git metadata, including the object store, into the shadow
  snapshot
- AND the proof lane MUST remain functionally equivalent to the pre-optimization runtime

#### Scenario: pre-commit reuses one prepared shadow root only until host mutation

- GIVEN `.githooks/pre-commit` runs its docker-backed semantic batch for one hook invocation
- AND the universal-gate mirror and the first pre-commit hook run observe the same host-visible repo
  snapshot
- WHEN the hook prepares one explicit shadow root for that batch
- THEN the mirror MAY reuse that prepared shadow root
- AND the first pre-commit hook run MAY reuse the same prepared root even when it later syncs
  worktree edits back to the host
- BUT if the hook stages autofixed files on the host before another docker-backed rerun
- THEN the next rerun MUST rematerialize the explicit shadow root before executing again

#### Scenario: cached shadow roots refresh minimal repo state before cross-invocation reuse

- GIVEN `di_effect_tooling.repo.autonomy.runtime.docker.shadow` receives one explicit repo-stable
  shadow root that was prepared by an earlier invocation
- AND the runtime retained the previous source HEAD, dirty-path set, and Docker alternates metadata
  for that root
- WHEN a later git-aware invocation requests refreshable reuse of that root
- THEN the runtime MUST refresh the changed worktree paths plus the minimal `.git` metadata contract
  required by the next git-aware step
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

The repository MUST provide one retained OpenSpec full-chain drill that reuses official CLI
validation, official schema and template surfaces, native MCP smoke, bridge-status capture, runtime
contract checks, and reusable host or container execution evidence as one portable verification
chain.

#### Scenario: Drill composes official CLI and host MCP proof

- GIVEN a maintainer runs the retained OpenSpec full-chain drill
- WHEN the drill executes its reusable steps
- THEN it MUST call official OpenSpec CLI validation surfaces and the tracked MCP smoke surface for
  the `openspec` server
- AND the retained host MCP proof MUST include an actual `openspec` MCP tool invocation rather than
  a readiness snapshot alone

#### Scenario: Drill can retain container MCP proof through the tracked runtime

- GIVEN the tracked [`tools/agentic`](../../../tools/agentic/) Docker runtime is available for the
  drill
- WHEN the drill verifies runtime-backed MCP proof
- THEN it MUST execute the same `di-effect workspace mcp smoke --servers openspec` contract inside
  the tracked `openspec` compose service
- AND the retained report MUST preserve the container result as a separate evidence step

#### Scenario: Drill retains bridge-status evidence separately

- GIVEN the retained drill verifies MCP bridge behavior
- WHEN it records supporting evidence
- THEN it MUST retain bridge-status metadata as a separate diagnostic artifact or report section
- AND bridge-status evidence MUST remain distinguishable from host or container MCP invocation
  evidence

#### Scenario: Drill reuses runtime contract validation

- GIVEN the repository publishes Docker and runtime contracts for OpenSpec-capable tooling
- WHEN the retained drill verifies runtime readiness
- THEN it MUST reuse the existing runtime contract check surface
- AND the retained drill MUST include the outcome in its consolidated verdict

### Requirement: Repo Proof Surfaces Are Typed And Composable

The repository MUST classify tests, examples, scripts, and tools through explicit proof-surface
contracts so proof lanes compose from declared `ProofSet`, `Narrative`, `Action`, and
`EnvironmentShell` roles rather than from auxiliary-directory assumptions alone.

#### Scenario: Proof planning uses declared surface roles

- GIVEN a change touches files under [`tests/`](../../../tests/), [`examples/`](../../../examples/),
  package-owned command-plane sources, or [`tools/`](../../../tools/README.md)
- WHEN a proof lane is selected or generated
- THEN the planner MUST resolve the touched surfaces through their declared proof, narrative,
  action, or environment roles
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

The repository pre-push hook MUST preserve diff-aware scope for new-branch pushes when it can derive
a merge-base from the tracked remote default head.

#### Scenario: new branch push resolves scope from remote default head

- GIVEN a push updates a local branch whose remote SHA is the zero object
- AND `refs/remotes/origin/HEAD` resolves to a tracked remote default branch
- WHEN `.githooks/pre-push` computes changed files
- THEN it MUST derive a fork-point or merge-base from that default branch to the local commit
- AND the hook MUST diff from that base to the local commit before deciding whether template checks
  are required

### Requirement: Strict Pre-Push Uses Direct Host-Safe Proof Steps When Available

The repository strict pre-push lane MUST decompose hosted-template validation, changed-only policy,
and changed-test proof into direct host-safe steps whenever those proof surfaces are explicitly
marked host-safe, rather than routing the same proof back through Docker-first CI orchestration.

#### Scenario: strict pre-push skips Docker gate for host-safe direct proof

- GIVEN strict pre-push enables universal-gate planning, hosted CI template checks, changed-only
  policy, and changed-test proof
- AND every runnable strict pre-push step is declared host-safe by the tracked execution-boundary
  policy
- WHEN `.githooks/pre-push` selects its execution plan
- THEN it MUST skip Docker gate startup
- AND it MUST execute the direct proof commands instead of wrapping them through
  `run_ci_pipeline --mode fast --check-hosted-templates`

#### Scenario: promotion readiness front-loads strict publication blockers

- GIVEN a task has completed implementation proof and is approaching closeout or publication
- WHEN `di-effect repo autonomy promotion-readiness --run-checks --strict` runs
- THEN the payload MUST report host-env readiness, coordination attention, active OpenSpec state,
  generated-artifact graph checks, whitespace diff checks, and changed-test proof state
- AND the payload MUST be fail-closed when checks have not run or any gate fails
- AND failed generated-artifact gates MUST include the remediation command that updates the relevant
  tracked artifact

#### Scenario: host-env bootstrap is serialized before command probes run

- GIVEN multiple local commands enter the root `di-effect` wrapper while the canonical host
  environment is missing or import-incomplete
- WHEN pixi install or locked-requirements sync is needed
- THEN the wrapper MUST serialize bootstrap writes with a worktree-local lock
- AND a later entrant MUST re-check import readiness after acquiring the lock before installing
  requirements
- AND command probes MUST NOT concurrently write the same pixi host environment

### Requirement: Collaboration Rewrite Probes Respect Known Changed Scope

The repository collaboration-hardening rewrite probes MUST honor the shared changed-files manifest
when the current scope is known, skipping unrelated rewrite probes while remaining conservative when
scope is unavailable.

#### Scenario: rewrite probes skip when changed scope misses governance surfaces

- GIVEN `di-effect repo opportunity collaboration-hardening` receives a concrete
  `DI_EFFECT_CHANGED_FILES_MANIFEST`
- AND no changed path touches the configured opportunity-engine governance surfaces
- WHEN the rewrite probes are evaluated
- THEN the script MUST record a pass outcome that explains the scope skip
- AND it MUST avoid executing the expensive rewrite probe commands

#### Scenario: rewrite probes stay conservative when scope is unknown

- GIVEN `di-effect repo opportunity collaboration-hardening` does not receive a concrete
  changed-files manifest
- WHEN the rewrite probes are evaluated
- THEN the script MUST run the rewrite probe commands conservatively
- AND it MUST continue validating rewrite drift before declaring success

#### Scenario: rewrite probes consume sanctioned changed-scope runtime helpers

- GIVEN `di-effect repo opportunity collaboration-hardening` needs to inspect front-loaded
  governance-facts changed scope
- WHEN the command resolves that scope
- THEN it MUST consume the repo-runtime changed-scope helper surface
- AND it MUST NOT import the low-level changed-scope transport reader directly
- AND scope-resolution error reporting MUST preserve typed finding rows and summary counts for
  downstream quality gates
- AND its human summary line MUST remain deterministic after those counts are computed

#### Scenario: rewrite governance logic can live in the tooling library surface

- GIVEN collaboration hardening needs reusable contract or rewrite-probe helpers
- WHEN the repository factors that logic out of the script entrypoint
- THEN the reusable helpers MAY live under `di_effect_tooling.repo`
- AND the script entrypoint MUST retain the orchestration responsibility instead of importing
  private helpers from another script module

#### Scenario: pre-push builds the registered collaboration-hardening command

- GIVEN `.githooks/pre-push` plans the collaboration-hardening proof step
- WHEN it resolves the executable command for that step
- THEN the command-plane registry MUST expose `repo.opportunity.collaboration-hardening`
- AND the hook MUST build that command through the registered command-plane tool id
- AND it MUST NOT reference a retired `scripts.maintenance.harden_collaboration` entrypoint

### Requirement: Full Policy Mode Reuses Safe Read-Only Acceleration

The repository MUST limit bounded read-only parallelism, cache-backed env overrides, and equivalent
repo-backed discovery or single-pass read accelerators in `di-effect policy run --mode full` to
optimizations that preserve repo-wide proof scope.

#### Scenario: full mode batches read-only steps in parallel

- GIVEN `di-effect policy run --mode full`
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

- GIVEN \[`scanning.py`\][implementation-import-boundary-scanning] runs inside
  `di-effect policy run --mode full`
- WHEN the checker resolves candidate files through repo-backed listing and derives both violation
  classes from one parse pass per file
- THEN it MAY reuse those accelerators
- AND it MUST still scan every Python file under the configured import-boundary roots

#### Scenario: full mode reuses single-pass Python 3.12 epoch analysis without narrowing scope

- GIVEN the Python 3.12 epoch readiness and portability import gates run inside
  `di-effect policy run --mode full`
- WHEN the checker parses each file with Python 3.12 syntax rules once and derives compatibility
  findings from consolidated tree analysis
- THEN it MAY reuse those accelerators
- AND it MUST still evaluate every file in the configured Python 3.12 epoch boundary

#### Scenario: full mode reuses hint-gated portability-import analysis without narrowing scope

- GIVEN \[`inspection.py`\][implementation-portability-inspection-hints] runs inside
  `di-effect policy run --mode full`
- WHEN the checker skips files that lack compat-policy text hints, derives import and attribute
  violations from one main tree walk, and resolves inline `-c` payloads only when source text can
  contain them
- THEN it MAY reuse those accelerators
- AND it MUST still evaluate every file in the configured compat-import surface and preserve the
  existing violation set

#### Scenario: full mode keeps tracked repo-root startup hooks inside compat-import scope

- GIVEN \[`inspection.py`\][implementation-portability-inspection-startup] runs inside
  `di-effect policy run --mode full`
- AND tracked repo-root startup hooks such as `repo_path_bootstrap.py`, `conftest.py`, or
  `sitecustomize.py` exist outside package source roots
- WHEN the checker resolves the compat-import surface through its configured extra paths
- THEN those startup hooks MUST remain inside the default compat-import scan scope
- AND the checker MUST preserve the same hint-gated analysis and existing violation behavior for
  that expanded surface

#### Scenario: full mode reuses cached MCP render-contract composition without narrowing scope

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/render_contract.py`
  ([implementation][implementation-mcp-render-contract]) runs inside
  `di-effect policy run --mode full`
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
- AND `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([implementation][implementation-doc-quality-command]) runs without explicit markdown paths and
  without `--all`
- WHEN the checker resolves its targets
- THEN it MUST scan only changed governed SSOT markdown files
- AND it MUST ignore changed non-SSOT paths outside that governed markdown surface

### Requirement: Changed-Test Proof Subprocesses Isolate Hook Control Env

Changed-test proof subprocesses MUST isolate hook-control environment from the delegated pytest run
and MUST delegate pytest basetemp selection to the test-runner owner so each proof run uses isolated
runner state.

#### Scenario: changed tests scrub hook-control env and use managed basetemp

- GIVEN `di-effect test changed` is launched from a hook or policy runtime that already exports
  `DI_EFFECT_CHANGED_FILES_MANIFEST`, `DI_EFFECT_PRE_PUSH_*`, or `DI_EFFECT_HOOK_RUNTIME_REEXEC`
  control env vars
- WHEN it delegates to `di-effect test run`
- THEN it MUST clear the manifest and hook-control env vars from the child test process
- AND it MUST preserve only test-runner env required by the selected proof surface, such as
  `DI_EFFECT_PROPERTY_TESTS`
- AND it MUST pass `--basetemp var/tmp/pytest` so the delegated pytest run uses the managed short
  temp root changed-only scope

#### Scenario: changed tests scrub hook-control env and delegate basetemp ownership

- GIVEN `di-effect test changed` is launched from a hook or policy runtime that already exports
  `DI_EFFECT_CHANGED_FILES_MANIFEST`, `DI_EFFECT_PRE_PUSH_*`, or `DI_EFFECT_HOOK_RUNTIME_REEXEC`
  control env vars
- WHEN it delegates to `di-effect test run`
- THEN it MUST clear the manifest and hook-control env vars from the child test process
- AND it MUST preserve only test-runner env required by the selected proof surface, such as
  `DI_EFFECT_PROPERTY_TESTS`
- AND it MUST NOT append a shared `--basetemp var/tmp/pytest` override
- AND the delegated `di-effect test run` surface MUST own run-specific pytest basetemp selection

#### Scenario: public proof launcher routes Hypothesis storage under var

- GIVEN a local proof run starts through the public `./di-effect` launcher
- AND the host environment has no custom `HYPOTHESIS_STORAGE_DIRECTORY`
- WHEN the launched Python process imports Hypothesis helpers that write storage-backed constants
- THEN Hypothesis storage MUST resolve under `var/cache/hypothesis`
- AND the proof run MUST NOT create `.hypothesis` in the repository root

### Requirement: Changed-Test Property Generators Stay Healthcheck-Stable

Property tests that can run under governance-critical changed-test publication lanes MUST avoid
avoidable slow-generation health-check failures when an equivalent bounded strategy can produce the
same semantic cases directly.

#### Scenario: pipeline cycle property uses direct unique step-name generation

- GIVEN the changed-test lane includes pipeline property tests
- WHEN Hypothesis generates step names for cycle-validation properties
- THEN the generator MUST produce unique step names from a bounded size without filtering arbitrary
  text values
- AND the property MUST continue proving that strict pipeline validation reports cycles

#### Scenario: pipeline unknown-edge property uses direct unique step-name generation

- GIVEN the changed-test lane includes pipeline property tests
- WHEN Hypothesis generates step names for unknown-edge validation properties
- THEN the generator MUST produce unique step names from a bounded size without filtering arbitrary
  text values
- AND the property MUST continue proving that strict pipeline validation reports unknown edge
  references

### Requirement: Changed-Test Proof Uses Structural Routing Before Fallback Scope

The repository MUST prefer exact mirrored tests and structural dependency targets before falling
back to coarse directory targets when `di-effect test changed` resolves impacted proof for changed
files.

#### Scenario: exact mirrored changed-tests entrypoint test suppresses generic fallback

- GIVEN \[`run.py`\][implementation-changed-tests-runtime] changes
- AND the selector can resolve
  `tests/unit/di_effect_tooling/tests/changed/entrypoints/test_command_kernel.py`
  ([proof][proof-changed-command-kernel])
- WHEN impacted tests are collected
- THEN the selector MUST include the exact mirrored test file
- AND it MUST NOT include the generic \[`tests/unit/di_effect_tooling/`\][proof-unit-tests-root]
  fallback directory for that path

#### Scenario: structural runtime dependents extend exact selection without reintroducing coarse scope

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/integration/runtime/suite.py`
  ([implementation][implementation-integration-suite]) changes
- AND the selector can resolve `tests/unit/di_effect_tooling/repo/integration/runtime/test_suite.py`
  ([proof][proof-integration-suite])
- AND companion integration-runtime tests import that runtime surface directly
- WHEN impacted tests are collected
- THEN the selector MUST include both the exact mirrored test and the structural companion tests
- AND it MUST still suppress unrelated fallback directories for that path

#### Scenario: structural package-to-script dependency suppresses package-wide fallback

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity`
  `collaboration_hardening.py` ([implementation][implementation-collaboration-hardening]) changes
- AND `tests/unit/di_effect_tooling/repo/opportunity/test_command.py`
  ([proof][proof-opportunity-command]) imports that package surface through the governed script
  consumer
- WHEN impacted tests are collected
- THEN the selector MUST include that structural dependent proof
- AND it MUST NOT fall back to the whole
  [`tests/unit/di_effect_tooling/`](../../../tests/unit/di_effect_tooling/) package directory for
  that path

### Requirement: Universal Gate Handoff Proof Routing Stays Surface-Specific

The repository MUST keep `handoff-recovery-contract` in the compiled universal gate scoped to
handoff-specific scripts and handoff report or artifact surfaces, and MUST keep those scopes aligned
with the agent-neutral handoff defaults.

#### Scenario: generic collaboration-runtime config does not select handoff proof

- GIVEN commit-stage universal-gate routing for
  \[`.config/tooling/control_plane/profiles/interactive.toml`\][config-control-plane-interactive-profile]
- WHEN the plan is compiled
- THEN the path MAY still resolve to `collaboration-runtime`
- AND the plan MUST NOT include `handoff-recovery-contract`

#### Scenario: generic proof-fabric script does not select handoff proof

- GIVEN commit-stage universal-gate routing for
  `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli`
  `work_tracking/control_plane_lock.py` ([implementation][implementation-control-plane-lock])
- WHEN the plan is compiled
- THEN the path MUST resolve to `proof-fabric`
- AND the plan MUST NOT include `handoff-recovery-contract`

#### Scenario: handoff-specific surfaces still select handoff proof

- GIVEN commit-stage universal-gate routing for
  `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/runtime`
  `handoff_recovery.py` ([implementation][implementation-handoff-recovery])
- OR a path under `var/reports/agent_session_handoffs/`
- OR a path under `var/artifacts/handoffs/`
- WHEN the plan is compiled
- THEN the plan MUST include `handoff-recovery-contract`
- AND stale coordination-runtime roots such as `var/tools/control_plane/` MUST NOT define
  handoff-proof scope

### Requirement: Collaboration Runtime Paths Select Dedicated Commit Proofs

The repository MUST route collaboration-runtime commit surfaces to dedicated proof leaves that match
their semantics instead of leaving those paths unproved or borrowing unrelated proofs.
Backend-neutral agent workflow proof routing MUST follow the active agent rule taxonomy paths.

#### Scenario: backend-neutral workflow surfaces select backend contract proof

- GIVEN commit-stage universal-gate routing for [`skills/README.md`](../../../skills/README.md)
- OR `skills/<skill>/agents/interface.yaml`
- OR [`rules/agents/protocol/coordination.md`](../../../rules/agents/protocol/coordination.md)
- OR [`AGENTS.md`](../../../AGENTS.md)
- WHEN the plan is compiled
- THEN the plan MUST include `agent-backend-contract`
- AND backend-neutral workflow surfaces MUST NOT rely on handoff or unrelated runtime proofs

#### Scenario: interactive collaboration profile selects execution-boundary proof

- GIVEN commit-stage universal-gate routing for
  \[`.config/tooling/control_plane/profiles/interactive.toml`\][config-control-plane-interactive-profile-runtime]
- OR
  \[`.config/tooling/control_plane/profiles/unattended.toml`\][config-control-plane-unattended-profile]
- OR [`.config/tooling/control_plane/git.toml`](../../../.config/tooling/control_plane/git.toml)
- OR \[`.config/tooling/control_plane/git.unattended.toml`\][config-control-plane-unattended-git]
- WHEN the plan is compiled
- THEN the plan MUST include `execution-boundary`
- AND those profile paths MUST NOT be left without commit-stage proof routing

### Requirement: Command-Plane Proof Execution Uses Explicit Changed-Scope Gates

Repository-local proof execution MUST run through registered command-plane tools and explicit
changed-scope sources. It MUST NOT require a standalone universal-gate command surface to plan or
execute proof sets.

#### Scenario: changed-scope proof commands retain explicit scope and policy attribution

- GIVEN an operator materializes changed-scope governance facts with
  `di-effect repo changed-scope materialize-governance-facts --working-tree-scope`
- AND runs `di-effect policy run --mode fast --governance-facts-manifest <manifest>`
- WHEN proof commands select policy and test gates from the command-plane registry
- THEN the selected changed-scope source MUST remain explicit in the command payload or
  governance-facts manifest
- AND selected proof obligations MUST remain attributable to the governing principles or policy
  contracts that selected them
- AND execution MUST fail closed when no explicit changed-scope source is available

#### Scenario: commit-root materialization excludes deleted target paths

- GIVEN commit-root changed-scope materialization resolves a target commit containing additions,
  copies, modifications, renames, type changes, and deletions
- WHEN it derives the selected target-side paths for governance-fact materialization
- THEN it MUST include only additions, copies, modifications, renames, and type changes
- AND it MUST exclude deleted paths because they are absent from the target tree
- AND remaining selected paths MUST continue through the existing activation-contract coverage
  validation without a deletion-specific exception

#### Scenario: pre-push planning retains deletions while governance facts use target paths

- GIVEN a pre-push update contains a deleted path together with target-side changes
- WHEN the hook resolves changed paths for planning and governance-fact materialization
- THEN policy and CI-template planning MUST retain the raw push path set, including deletions
- AND governance-fact materialization MUST use a target-side scope that excludes deleted paths
- AND the hook MUST fail before semantic proof when raw scope is known but target-side governance
  scope cannot be resolved

### Requirement: Proof Execution Evidence Summarizes Command-Plane Runs

The repository MUST summarize proof execution from current command-plane reports, evidence
artifacts, or chronicle rows without introducing retired universal-gate report commands.

#### Scenario: proof summary preserves routing and execution signals

- GIVEN policy and changed-test proof commands emit structured report metadata or evidence rows
- WHEN operators inspect proof execution summaries through registered command-plane report or check
  surfaces
- THEN the summary MUST expose command, scope-source, selected proof, and verdict information
- AND the rendered report MUST expose tightening signals without changing proof routing or verdicts
- AND retired universal-gate report command IDs MUST remain absent from the command-plane registry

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
- AND the emitted report metadata MUST include `level = "error"`, `report_type = "check_failure"`, a
  stable report title, and structured section payloads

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

The proof lane MUST run opportunity learning through one bundled orchestration that tunes both skill
and refactor lanes, verifies fresh discovery and sync artifacts, and summarizes skip/convergence
outcomes before unattended execution is reported.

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
- AND the learning/runtime helper that interprets the sync report MUST preserve the same breakdown
  for downstream schedule and operator surfaces

### Requirement: Full Policy Mode Preserves Governed Full-Scan Semantics

The repository MUST preserve repo-wide semantics when it runs `di-effect policy run --mode full`;
every governed proof-lane step whose normative contract is repo-wide MUST execute with repo-wide
scope and MUST NOT silently degrade to changed-only semantics.

#### Scenario: SSOT metadata root fallback becomes explicit advisory full scan

- GIVEN a repo-wide or catalog-style doc proof plan only has broad SSOT root targets rather than
  explicit markdown files
- WHEN it materializes the SSOT metadata step command
- THEN the lane MUST call `di-effect docs check quality ssot-metadata --all`
- AND advisory full-scan planning MAY add `--warn-only` without redefining changed-only behavior

#### Scenario: changed-scope doc proof keeps explicit markdown targets

- GIVEN a changed-only doc proof plan resolves explicit governed SSOT markdown files
- WHEN it materializes the SSOT metadata step command
- THEN the lane MUST pass those markdown paths directly to the checker
- AND it MUST NOT replace that concrete changed scope with `--all`

#### Scenario: compatibility authority proof stays repo-wide in full mode

- GIVEN

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/compat/capability_authority.py
  ```

  runs inside `di-effect policy run --mode full`

- WHEN the lane materializes the governed full-mode policy steps
- THEN it MUST execute the check against its configured repo-wide scan roots
- AND it MUST NOT silently narrow that proof to changed-only files or one package-local scope

### Requirement: Local CI Pipeline Mirrors Hosted CI Validation Surfaces

The local CI pipeline MUST validate hosted CI definitions through a shared hosted-CI stage that can
cover GitHub and GitLab providers without thickening the pipeline entrypoint.

#### Scenario: local CI pipeline runs one shared hosted-CI stage

- GIVEN `di_effect_tooling.repo.ci.pipeline.control` builds its stage plan
- WHEN hosted CI validation is enabled
- THEN it MUST include one `hosted_ci_lint` stage
- AND that stage MUST call `di_effect_tooling.repo.ci.cli.templates`
- AND the downstream `pre_commit`, policy, and test stages MUST keep their existing order

#### Scenario: retired GitLab-specific skip alias is rejected

- GIVEN an operator passes the retired GitLab-specific hosted-CI skip alias
- WHEN `di_effect_tooling.repo.ci.pipeline.control` parses its CLI options
- THEN it MUST reject the unsupported option
- AND operators MUST use `--skip-hosted-ci-lint` to skip the hosted-CI validation stage

#### Scenario: shared hosted-CI validator can target one provider or both

- GIVEN `di_effect_tooling.repo.ci.cli.templates` runs
- WHEN the operator selects `--target github`, `--target gitlab`, or `--target all`
- THEN the validator MUST run only the selected provider validations
- AND GitLab validation MUST continue to reuse the focused GitLab helper layer

### Requirement: Hosted CI Governance Reuses One Canonical External Tool Catalog

Hosted-CI-adjacent governance surfaces MUST reuse one canonical external quality tool catalog for
mature tool metadata, target discovery, and provider execution posture.

#### Scenario: advisory and inventory surfaces share one tool catalog

- GIVEN advisory audits and quality inventory generation inspect mature external quality tools
- WHEN they build their plans or reports
- THEN they MUST reuse one canonical catalog for tool metadata and discovered targets
- AND GitHub workflows MUST remain governed through `actionlint`
- AND GitLab hosted validation MUST prefer `glab ci lint`
- AND `gitlab-ci-local` MAY remain available only as a local fallback surface

#### Scenario: inventory artifacts report external quality tool coverage

- GIVEN `di-effect repo quality-inventory generate` builds its payload
- WHEN mature external quality tools are discovered
- THEN the inventory MUST include external quality tool counts and target counts
- AND it MUST render the discovered external quality tools in the generated Markdown artifact

#### Scenario: canonical quality-inventory entrypoints remain executable

- GIVEN an operator runs `di-effect repo quality-inventory generate --help` or launches another
  hosted-CI-adjacent script entrypoint directly from its file path
- WHEN the invoked surface initializes
- THEN it MUST bootstrap the repo-local import context before importing those script modules
- AND direct script execution MUST succeed without requiring package-style invocation

### Requirement: Proof Checks Reuse Single-Pass File Inventories Without Narrowing Scope

Proof-lane checks MUST reuse one prepared repo-relative file inventory, one single-pass text scan,
or one archive snapshot across fast and full policy modes when the acceleration preserves the
existing candidate scope, allowed-file exemptions, and emitted finding set.

#### Scenario: config-layout literal checks reuse one Python-source inventory

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py`
  ([implementation][implementation-config-layout]) runs in a proof lane
- WHEN it validates runtime-env path literals and governed artifact path literals
- THEN it MUST scan each candidate Python file at most once per invocation for those literal
  families
- AND it MUST still enforce every literal-policy family against the same candidate set and
  allowed-file exemptions

#### Scenario: section-governance reuses normalized repo-relative candidates

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli` `sections.py`
  ([implementation][implementation-section-governance]) runs in changed-only or full-scan mode
- WHEN it resolves tracked candidates before policy filtering
- THEN it MUST reuse one normalized repo-relative candidate inventory instead of repeatedly
  realpath-normalizing the same files for unchanged decisions
- AND it MUST still evaluate every candidate file selected by the governance policy

#### Scenario: OpenSpec archive layout planning reuses one archive snapshot

- GIVEN `di-effect repo openspec archive-layout --check` runs in a proof lane
- WHEN it plans migrations, task synchronization, reference rewrites, redirect cleanup, bucket
  cleanup, and archive-directory renames
- THEN it MUST reuse one read-only archive snapshot rather than rescanning archive markdown
  separately per subplanner while preserving the same cleanup verdict and planned actions

### Requirement: Section-Governance CLI Config Surfaces Stay Distinct

The section-governance proof-lane entrypoint MUST keep the shared CLI runtime-config surface
distinct from the section-governance policy-config surface so direct help rendering, direct
invocation, and proof-lane composition remain warning-free and unambiguous.

#### Scenario: help renders shared and policy config flags without collision

- GIVEN an operator runs `di-effect repo check governance sections --help`
- WHEN the command registers shared CLI adapter options and section-governance business options
- THEN it MUST expose the shared runtime-config flag on `--config`
- AND it MUST expose the section-governance policy path on a distinct flag
- AND help rendering MUST complete without duplicate-parameter warnings

#### Scenario: policy lane keeps the shared config contract intact

- GIVEN `di-effect policy run --mode fast --changed-only` materializes the
  `check_section_governance` step
- WHEN the proof lane composes the script through the shared CLI adapter
- THEN the step MUST preserve the shared `--config` runtime meaning
- AND script-local policy path selection MUST remain available through the dedicated policy flag
- AND the proof step MUST compose cleanly with the governed CLI framework surface

#### Scenario: retired default-check no-op is rejected

- GIVEN an operator invokes the section-governance CLI in its default check mode
- WHEN the operator passes the retired `--check` no-op to `di-effect repo check governance sections`
  or `di-effect repo check governance root-sections`
- THEN the CLI MUST reject the unsupported option
- AND policy-lane command composition MUST invoke the default check mode without emitting that
  retired flag

### Requirement: Serial Hook Shadow Runtime Avoids Wrapper Python Startup

Serial Docker-backed hook shadow execution MUST use a direct host-side runtime adapter when the
caller already runs inside a host Python hook process, while preserving the retained CLI/manual
shadow entrypoint for non-hook callers.

#### Scenario: pre-commit dispatches one serial Docker shadow command directly

- GIVEN `.githooks/pre-commit` already runs inside a host Python process
- AND it needs to execute one Docker-backed shadow command with streamed output and index-lock retry
- WHEN the hook dispatches that serial shadow lane
- THEN it MUST call the host-side shadow runtime directly instead of spawning the retained
  docker-shadow CLI wrapper
- AND it MUST preserve shadow-root reuse, sync-back behavior, and captured stdout semantics for
  autofix retry decisions

#### Scenario: shared shadow lifecycle uses the same direct runtime

- GIVEN `.githooks/pre-commit` or `.githooks/pre-push` prepares or cleans one reusable shadow root
  for a serial batch
- WHEN the hook performs the lifecycle action
- THEN it MUST call the host-side shadow runtime directly
- AND the shared lifecycle helper MUST stay decoupled from CLI wrapper command construction

#### Scenario: parallel capture lanes retain the wrapper boundary when needed

- GIVEN `.githooks/pre-push` runs parallel Docker-backed template checks with isolated captured
  output
- WHEN the hook executes those parallel workers
- THEN it MAY keep the existing wrapper-command path for deterministic capture isolation
- AND the serial direct-runtime optimization MUST NOT weaken proof coverage or alter
  operator-visible results

### Requirement: Hosted OpenSpec Smoke Uses A Repo-Bootstrapped Entrypoint

Hosted proof lanes that run OpenSpec-sensitive MCP smoke MUST invoke one repository-owned wrapper
that bootstraps repo paths before delegating to the canonical MCP smoke command.

#### Scenario: GitHub Actions routes OpenSpec-sensitive smoke through the wrapper

- GIVEN the hosted GitHub Actions policy lane evaluates a diff that touches OpenSpec-sensitive paths
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST execute `di-effect workspace mcp smoke --use-ai-config --servers openspec`
- AND the hosted YAML MUST keep the smoke step diff-scoped

#### Scenario: GitLab CI routes OpenSpec-sensitive smoke through the wrapper

- GIVEN the hosted GitLab policy lane evaluates a diff that touches OpenSpec-sensitive paths
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST execute `di-effect workspace mcp smoke --use-ai-config --servers openspec`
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
- THEN the lane MUST run `di-effect workspace mcp sync-local-clients --ensure-venv`
- AND it MUST run
  `di-effect workspace mcp smoke --mcp-config .ai/mcp/mcp.json --ensure-venv --servers openspec`

#### Scenario: GitLab CI prepares repo-local MCP runtime before hosted smoke

- GIVEN the hosted GitLab policy lane evaluates an OpenSpec-sensitive diff
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST run `di-effect workspace mcp sync-local-clients --ensure-venv`
- AND it MUST run
  `di-effect workspace mcp smoke --mcp-config .ai/mcp/mcp.json --ensure-venv --servers openspec`

#### Scenario: Non-OpenSpec diffs do not force MCP runtime preparation

- GIVEN the hosted policy lane evaluates a diff outside the OpenSpec-sensitive scope
- WHEN the hosted policy lane runs
- THEN the repo-local MCP config sync and hosted smoke preparation MUST skip with the smoke step
- AND the remaining hosted proof lane MUST continue normally

### Requirement: Hosted OpenSpec Smoke Retains Actionable Diagnostics

Hosted proof lanes that run repo-local OpenSpec MCP smoke MUST keep the smoke bounded while
preserving enough diagnostic evidence to distinguish runner scheduling failures from smoke runtime
timeouts.

#### Scenario: hosted OpenSpec smoke identifies timeout phase

- GIVEN hosted GitHub or GitLab policy reaches a runner and starts repo-local OpenSpec MCP smoke
- WHEN the OpenSpec MCP tool call exceeds its timeout budget
- THEN the smoke failure output MUST identify the `openspec` server, the timed-out phase, and the
  captured stderr log path
- AND the hosted policy lane MUST retain `var/tools/mcp/smoke` as an artifact with a non-hidden
  placeholder when the changed scope skipped smoke log generation
- AND the repo-local OpenSpec smoke tool call MUST use a timeout budget of at least 180 seconds for
  clean-runner `npx` cold-start behavior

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
- AND release-promotion enforcement MUST remain limited to the tracked integration and release
  branches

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

#### Scenario: hosted GitLab proof lanes avoid irrelevant Mermaid browser bootstrap

- GIVEN a hosted GitLab proof lane runs a fast changed-scope proof with a resolvable base/head
- WHEN the changed scope does not include Mermaid render configuration, Mermaid render code, CI
  bootstrap code, or Markdown files containing Mermaid fences
- THEN the lane MUST skip Chromium-compatible browser bootstrap before proof execution
- AND it MUST still install the browser fail-closed for full, scheduled, unavailable-diff, or
  Mermaid-relevant changed scopes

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
- AND the hosted validation entrypoint MUST emit an explicit skip instead of failing only because no
  CI-safe GitLab validator backend is available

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

- GIVEN

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/resources/pipeline_specs.py
  ```

  is loaded directly from its file path in a Python process without repository `PYTHONPATH`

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

Compatibility proofs MUST keep optional-backend import failures and compatibility export checks
observable on supported runtime surfaces.

#### Scenario: explicit backend selection raises deterministic import failures

- GIVEN compat validation requests the `immutables` or `pyrsistent` map backend explicitly
- WHEN the backend dependency is unavailable
- THEN the compat helper MUST raise `ImportError` from the backend load path
- AND the failure MUST remain interceptable through the standard import hook path used by the proof

#### Scenario: compatibility export checks remain importable on wrapper surfaces

- GIVEN proof lanes or tests import compatibility names from runtime wrapper modules
- WHEN the underlying helpers move to narrower modules
- THEN those compatibility names MUST remain importable from the wrapper surfaces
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

- GIVEN the local `pre-push` hook validates primary-worktree invariants before dispatching proof
  steps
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
- AND downstream skill-opportunity runtime MUST classify that reason as a converged skip rather than
  a learning sample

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

- GIVEN `di_effect_tooling.workflow.execution.agentic_workflow` writes one summary artifact
- WHEN `di_effect_tooling.repo.control_plane.checks.runtime.workflow_summary` validates that
  artifact
- THEN the summary MUST include the tracked required-reading set
- AND it MUST include non-empty `evidence_refs` and `next_steps` fields
- AND each referenced evidence file MUST resolve inside the evidence directory

#### Scenario: latest handoff contract requires batch-relative evidence and remediation guidance

- GIVEN `di-effect repo governance report handoff-recovery` writes one contract for the latest
  handoff batch
- WHEN `di_effect_tooling.repo.control_plane.checks.runtime.handoff_recovery` validates that
  contract
- THEN the contract MUST include non-empty `next_steps`
- AND any listed `evidence_refs` MUST be unique batch-relative file paths
- AND the checker MUST fail when the batch path or an evidence reference does not resolve

#### Scenario: empty handoff state still produces actionable guidance

- GIVEN no handoff batches exist under the tracked handoff root
- WHEN `di-effect repo governance report handoff-recovery` writes the empty-state contract
- THEN the contract MAY emit empty `evidence_refs`
- AND it MUST still emit non-empty `next_steps` that explain how to create the first handoff batch

### Requirement: Fast Governance Lanes Keep Structural Contracts Synchronized

The repository MUST expose dedicated fast-lane checks for structural repo and doc contracts, and it
MUST fail fast when generated governance surfaces drift from their canonical sources.

#### Scenario: changed-only fast policy includes structural governance checks

- GIVEN `di-effect policy run --mode fast --changed-only` touches repo-root or agent guidance
  surfaces
- WHEN the repo-structure proof lane is compiled
- THEN it MUST include dedicated repo-root layout and agent-guide contract checks
- AND those checks MUST run as proof surfaces instead of remaining narrative guidance only

#### Scenario: fast doc checks fail on stale generated registry or auto-block surfaces

- GIVEN changed markdown touches governed docs such as `framework-overview.md` or registry views
- WHEN `di-effect docs check fast` executes
- THEN it MUST run generated registry-sync and auto-block freshness checks
- AND the lane MUST fail until those generated surfaces are synchronized

#### Scenario: config-layout proof stays stable under Windows-local path constraints

- GIVEN config-layout proof validates SSOT-module allowlist exemptions on Windows
- WHEN the proof materializes temporary local fixtures for those allowed modules
- THEN the fixture strategy MUST avoid path-length false failures
- AND the proof MUST preserve the same allowlist contract instead of weakening policy coverage

### Requirement: Full Policy Pydoclint Reuses Available Diff Scope

`run_policy` MUST reuse available changed-file scope for the `pydoclint` policy step and MUST NOT
fall back to repo-wide docstring lint when the current worktree diff is known and contains no
eligible Python targets.

#### Scenario: full policy with docs-only diff skips pydoclint

- GIVEN `di-effect policy run --mode full` resolves changed files for the current worktree
- AND the resolved diff contains only non-Python changes such as docs or config files
- WHEN the policy step graph is assembled
- THEN `Check pydoclint` MUST NOT be emitted
- AND the proof lane MUST NOT widen to repo-wide `pydoclint` solely because no eligible Python
  targets were touched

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

- GIVEN `.config/ci/templates/hosted/gitlab-ci.yml` changes hosted arm64 proof bootstrap commands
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

The system MUST provide a 'ParityHarness' capable of comparing step-level outputs between different
runner implementations.

#### Scenario: Golden Pipeline Parity

- Given a validated golden pipeline spec
- When executed through both baseline and IR-first runners
- Then all step results MUST be bit-for-bit identical.

### Requirement: Proof Execution Uses Registered Command-Plane Changed-Scope Gates

Repository-local proof execution MUST run through registered command-plane tools and explicit
changed-scope governance facts. Retired universal-gate command and report IDs MUST NOT be restored
as compatibility facades.

#### Scenario: policy proof execution consumes explicit governance facts

- GIVEN changed-scope governance facts were materialized through the registered command plane
- WHEN policy proof execution runs with a governance-facts manifest
- THEN the selected scope source MUST remain explicit
- AND the selected proof obligations MUST stay attributable to their governing policy contracts
- AND proof execution MUST fail closed when no explicit scope source is available

#### Scenario: retired universal-gate command IDs stay absent

- GIVEN the command-plane registry is the public command authority
- WHEN registry tests inspect governance command IDs
- THEN retired universal-gate command and report IDs MUST be absent
- AND no governance-kernel registry extension MAY be restored as a compatibility surface

### Requirement: Mapping-Helper Proof Rules Derive From Tracked Repo Policy

The mapping-helper proof lane MUST keep

```text
packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
```

as its stable CLI entrypoint, but its governed rule inventory MUST be derived from a tracked repo
policy surface through typed loader code instead of a hard-coded Python constant block.

#### Scenario: checker loads governed inventory from tracked policy

- GIVEN maintainers update mapping-helper proof inventory
- WHEN

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  resolves scan roots, allowlists, helper exception rules, TOML write markers, or operator hint text

- THEN it MUST source those values from `.config/tooling/repo/mapping_helper_usage.toml` through
  `di_effect_tooling.repo.mapping_helper_usage_policy`
- AND the proof lane MUST preserve the existing `check_mapping_helper_usage.py` execution surface
- AND violation categories and operator guidance MUST remain semantically equivalent to the
  pre-policy behavior

### Requirement: Python AST Proof Lanes Reuse One Bound Alias-Family Kernel

Python proof lanes that repeat the same import-alias family mechanics MUST be able to bind
projected-module and imported-symbol alias families from one shared AST resolution kernel while
preserving their existing diagnostics and local policy ownership.

#### Scenario: mapping-helper proof checks reuse bound alias-family resolvers

- GIVEN `check_mapping_helper_usage.py` needs multiple JSON, TOML, text IO, loader, and hook alias
  families over the same shared AST resolution primitives
- WHEN it binds those repeated families from the shared resolution kernel
- THEN it MAY reuse one bound alias-family helper for that work
- AND the checker MUST preserve the same issue wording, collector order, and rule-local policy
  tables as before the extraction

#### Scenario: bound alias-map resolvers keep caller-controlled symbol selection

- GIVEN one proof rule needs to bind a stable import source module but still vary the allowed symbol
  set at the call site
- WHEN it uses the shared bound alias-map resolver
- THEN the source module binding MUST remain fixed by the shared helper
- AND allowed symbol selection MUST remain local to the caller rather than being hard-coded in the
  kernel

### Requirement: Python AST Proof Lanes Reuse One Governed Collector Runtime Kernel

Python proof lanes that scan governed repository roots MUST be able to derive allowlist filtering,
parsed-module visitor dispatch, and reusable boundary-parse orchestration from one shared runtime
helper while preserving their existing rule predicates and diagnostics.

#### Scenario: mapping-helper proof checks reuse one shared collector runtime

- GIVEN `check_mapping_helper_usage.py` needs to scan governed Python roots, skip allowlisted paths,
  and run one AST collector per parsed module
- WHEN it evaluates those orchestration mechanics
- THEN it MAY reuse one shared Python AST collector runtime helper for that work
- AND the checker MUST preserve the same proof entrypoint, issue wording, and collector order as
  before the extraction

#### Scenario: boundary-parse collector reuse preserves taint and root semantics

- GIVEN one proof rule needs to flag parser calls whose first argument flows from a governed text
  boundary
- WHEN it reuses the shared boundary-parse collector runtime
- THEN assignment-taint propagation and call matching MUST remain equivalent to the pre-extraction
  behavior
- AND governed root scanning MUST still support allowlist filtering and extensionless githook Python
  entrypoints where configured

### Requirement: Python AST Proof Lanes Reuse One File-Scan Runtime Kernel

Filesystem-backed Python proof lanes that scan many modules MUST be able to derive repo-relative
path iteration, AST parsing, and normalized parse-error collection from one shared runtime helper
while preserving their stable CLI entrypoints and proof semantics.

#### Scenario: mapping-helper and TOML parser checks reuse one runtime kernel

- GIVEN repository proof checks need to scan Python modules and parse them into `ast`
- WHEN `check_mapping_helper_usage.py` or TOML-parser helper enforcement runs
- THEN they MAY reuse one shared Python AST file-scan runtime helper for path iteration, source
  loading, AST parsing, and `parse error:` diagnostics
- AND their existing proof entrypoints and issue wording MUST remain semantically equivalent to the
  pre-extraction behavior

### Requirement: Python AST Proof Lanes Reuse One Pattern-Collector Runtime Kernel

Python proof lanes that dispatch one ordered pattern-rule family per parsed module MUST be able to
reuse one shared governed pattern-collector runtime while preserving their existing rule builders,
diagnostics, and collector ordering.

#### Scenario: mapping-helper generic-helper collection reuses the shared pattern runtime

- GIVEN `check_mapping_helper_usage.py` builds one ordered generic-helper rule family per parsed
  module
- WHEN it dispatches those rules over governed repository roots
- THEN it MAY reuse one shared pattern-collector runtime for that orchestration
- AND the checker MUST preserve the same issue wording, rule order, and governed root scope as
  before the extraction

#### Scenario: shared pattern runtime preserves governed filtering

- GIVEN one proof lane reuses the shared pattern-collector runtime over governed roots
- WHEN allowlisted paths or extensionless githook entrypoints are present
- THEN allowlisted paths MUST still be skipped
- AND configured extensionless githook Python entrypoints MUST still be scanned

### Requirement: Python AST Proof Lanes Reuse One Pattern-Family Kernel

Python proof lanes that repeat generic pattern families MUST be able to derive import-plus-
attribute issue families and canonical helper-name resolution over direct and module-backed calls
from one shared pattern helper while preserving local policy rows, diagnostics, and rule ordering.

#### Scenario: mapping-helper generic rows expand through one shared pattern-family helper

- GIVEN `check_mapping_helper_usage.py` declares local generic-helper policy rows with issue text
  and path allowlists
- WHEN it expands those rows into ordered import and attribute-call issue rules
- THEN it MAY reuse one shared pattern-family helper for that expansion
- AND the checker MUST preserve the same rule order and issue wording as before the extraction

#### Scenario: single-hop private-wrapper resolution accepts direct and module-backed helpers

- GIVEN one proof rule needs to resolve a canonical helper name from either a direct imported alias
  or a `module_alias.helper(...)` call
- WHEN it uses the shared pattern-family helper-name resolver
- THEN the resolver MUST return the canonical helper name only for allowed helper names
- AND foreign attribute calls or unbound module aliases MUST not resolve successfully

### Requirement: Python AST Proof Lanes Reuse One Ordered Issue-Pattern Kernel

Python proof lanes that flag repeated AST usage shapes MUST be able to derive ordered import,
attribute-call, and single-hop private-wrapper issue matching from one shared pattern helper while
preserving their existing diagnostics and rule sequence.

#### Scenario: mapping-helper generic-helper checks reuse one ordered pattern helper

- GIVEN `check_mapping_helper_usage.py` needs to flag import-from symbols, module-backed helper
  calls, and single-hop private-wrapper forwards inside one proof lane
- WHEN it evaluates those repeated AST pattern mechanics
- THEN it MAY reuse one shared Python AST pattern helper for that work
- AND the checker MUST preserve the same issue wording and declared rule order as before the
  extraction

#### Scenario: declared pattern order remains authoritative

- GIVEN one proof lane declares multiple AST issue rules over the same parsed module
- WHEN the shared pattern helper evaluates those rules
- THEN collected issues MUST be emitted in declared rule order
- AND matching nodes within one rule MUST continue to preserve the helper's existing traversal order

### Requirement: Python AST Proof Lanes Reuse One Name-Resolution Runtime Kernel

Python proof lanes that inspect import aliases or direct module-backed calls MUST be able to derive
import alias discovery, dotted attribute resolution, direct call matching, and positional-or-keyword
argument lookup from one shared runtime helper while preserving their existing rule predicates and
diagnostics.

#### Scenario: mapping-helper proof checks reuse one shared resolution layer

- GIVEN `check_mapping_helper_usage.py` needs to resolve direct imports, `from ... import ...`
  aliases, dotted module attributes, or direct `module.function(...)` calls
- WHEN it evaluates those low-level AST resolution mechanics
- THEN it MAY reuse one shared Python AST resolution helper for that work
- AND the checker MUST preserve the same proof entrypoint and issue wording as before the extraction

#### Scenario: positional and keyword argument lookup remain equivalent

- GIVEN one proof rule needs an argument that may be passed by position or keyword
- WHEN it reads that argument through the shared AST resolution helper
- THEN the helper MUST return the same effective argument node as the pre-extraction logic
- AND keyword lookup MUST remain available when the positional slot is absent

### Requirement: Python AST Proof Visitors Reuse One Taint-Scope Runtime Kernel

Python proof lanes that track inherited name taint across `ast` visitors MUST be able to derive
scope inheritance, assignment-target discovery, and normalized issue collection from one shared
runtime helper while preserving their existing rule predicates and diagnostics.

#### Scenario: mapping-helper proof visitors reuse one shared visitor mechanics layer

- GIVEN `check_mapping_helper_usage.py` needs inherited scopes for line-read, JSON-write,
  TOML-write, direct-text, or boundary-parse checks
- WHEN it instantiates its rule-specific visitors
- THEN those visitors MAY reuse one shared Python AST taint-scope runtime helper for nested scope
  push/pop, assignment-target propagation, and issue collection
- AND the checker MUST preserve the same proof entrypoint and issue wording as before the extraction

#### Scenario: shared target-name iteration stays stable across AST helpers

- GIVEN repository AST helpers need local assignment-target names from `ast.Assign` or
  `ast.AnnAssign` targets
- WHEN they walk simple names, tuples, or lists
- THEN they MUST derive those target names through one shared helper
- AND target discovery behavior MUST remain semantically equivalent to the pre-extraction logic

### Requirement: Python AST Proof Lanes Reuse One Visitor-Builder Collector Kernel

Python proof lanes that run one issue-collecting visitor per parsed module MUST be able to reuse one
shared visitor-builder collector runtime while preserving their existing visitor semantics,
diagnostics, and collector ordering.

#### Scenario: mapping-helper proof checks reuse the shared visitor lifecycle runtime

- GIVEN `check_mapping_helper_usage.py` owns multiple visitor-based collectors with different local
  constructor arguments
- WHEN those collectors run one visitor per parsed module
- THEN they MAY reuse one shared visitor-builder collector runtime for that lifecycle
- AND the checker MUST preserve the same issue wording, path policy, and collector ordering as
  before the extraction

#### Scenario: shared visitor-builder runtime preserves governed filtering

- GIVEN one proof collector uses the shared visitor-builder runtime over governed repository roots
- WHEN allowlisted paths or extensionless githook entrypoints are present
- THEN allowlisted paths MUST still be skipped
- AND configured extensionless githook Python entrypoints MUST still be scanned

### Requirement: Command-Plane Check Bindings Use Canonical Module Entrypoints

Registered proof and governance check commands MUST bind through the canonical module `main`
declaration unless a non-check command explicitly owns a different callable surface. The
command-plane registry MUST NOT retain `CLI_CHECK` callable-attribute overrides as compatibility
residue for issue-check declarations.

#### Scenario: registry defaults issue checks to module main

- GIVEN a governed check module exposes its canonical command declaration as `main`
- WHEN the command-plane catalog or a registry extension declares that check as a callable command
- THEN the effective callable attribute MUST resolve to `main`
- AND the registry entry MUST NOT carry a per-command or extension-default `CLI_CHECK` override

#### Scenario: root issue family stays on the same command surface

- GIVEN root-issue and scoped issue-check declarations are registered in the command-plane catalog
- WHEN registry tests inspect their callable bindings
- THEN those specs MUST bind to `main`
- AND no parallel `CLI_CHECK` binding surface MAY remain as active registry truth

#### Scenario: governance reads command identity from the registry model

- GIVEN a governance check needs to prove that required commands remain registered
- WHEN the command-plane manifest represents command identity as path arrays
- THEN the check MUST validate the loaded command-plane spec or lookup projection
- AND it MUST NOT require extension JSON to duplicate dotted command ids solely for text scanning

### Requirement: Typer Command Entrypoints Use Canonical App-Main Bindings

Typer command modules that expose a public `main` entrypoint MUST bind that entrypoint through the
canonical app-main factory instead of retaining local wrapper functions that only forward `argv`.

#### Scenario: Typer app main is bound directly

- GIVEN a command module owns a Typer `app`
- WHEN it exposes the command-plane `main` entrypoint
- THEN `main` MUST be the canonical app-main binding for that app
- AND the module MUST NOT retain a local wrapper function whose only behavior is forwarding `argv`

#### Scenario: wrapper copies are rejected by shape governance

- GIVEN convergence-shape governance scans command modules
- WHEN it finds a local Typer `main(argv)` wrapper that only calls the canonical app-main helper
- THEN it MUST count the wrapper as entrypoint residue
- AND strict convergence-shape MUST fail until the module uses the direct app-main binding

### Requirement: Governance Proof Lanes Preserve Semantics While Reducing Repeated Work

Governance proof lanes MUST preserve the same governed target scope, diagnostics, and failure
behavior as the uncached serial implementation, and MAY use repo-state cache hits, host-scaled
worker selection, shared per-process policy state, and conservative source prefilters to reduce
repeated runtime work.

#### Scenario: repo-state cache hit skips a stable expensive proof

- GIVEN a proof lane has a repo-state fingerprint that covers its policy inputs, source inputs, and
  output contract
- AND those inputs have not changed since the prior successful run
- WHEN the policy runner evaluates the lane preflight
- THEN it MAY skip the expensive proof command
- AND it MUST report the skip as a cache hit instead of silently omitting the lane
- AND a changed fingerprint MUST force the command to execute again

#### Scenario: host-scaled workers preserve explicit overrides

- GIVEN a file-local proof lane has enough targets to benefit from process chunking
- WHEN no lane-specific worker override is set
- THEN the lane MAY derive worker count from available host CPU and target count
- AND it MUST cap worker count by the lane resource class
- AND an explicit environment override MUST remain authoritative for reproducible sweeps

#### Scenario: conservative prefilter cannot hide a diagnostic

- GIVEN a proof lane applies a whole-file token prefilter before AST or line-level scanning
- WHEN a file lacks every token that can introduce that issue family
- THEN the lane MAY skip the expensive scanner for that file
- BUT if any trigger token is present, the lane MUST run the governed scanner and preserve existing
  diagnostics

#### Scenario: proof text reads use the canonical boundary

- GIVEN a proof lane needs both whole-text and line views of a governed file
- WHEN it reads that file during a governance run
- THEN it MUST use the canonical text IO boundary that returns the text and split lines together
- AND it MUST NOT open-code `Path.read_text(...).splitlines()` inside the proof lane

#### Scenario: preflight cache diagnostics expose match predicates

- GIVEN policy preflight cache diagnostics are enabled
- WHEN an entrypoint-bound preflight cache probe cannot resolve the step command or rejects an
  unsupported payload
- THEN it MUST emit a bounded payload diagnostic with cache key, module, reason, payload tokens, and
  command tokens
- WHEN a bound cache predicate evaluates a cache entry
- THEN it MUST emit a bounded match diagnostic with cache path, entry count, key presence, cached
  fingerprint, expected fingerprint, output status, hit status, and reason
- AND these diagnostics MUST NOT change cache-hit semantics

#### Scenario: preflight cache diagnostics expose cache load predicates

- GIVEN policy preflight cache diagnostics are enabled
- WHEN a bound cache predicate evaluates a standard fingerprint-cache payload
- THEN its bounded match diagnostic MUST include the cache load reason, persisted cache payload
  version, expected cache payload version, cache path, entry count, key presence, cached
  fingerprint, expected fingerprint, output status, hit status, and match reason
- AND cache load reasons MUST distinguish unavailable files, unreadable payloads, schema version
  mismatches, non-mapping entry payloads, and valid payloads
- AND these diagnostics MUST NOT change cache-hit semantics

#### Scenario: entrypoint preflight probes use the default root cache path

- GIVEN an entrypoint-bound preflight cache probe has no cache path environment override
- AND the standard cache payload exists at the binding's default path under the repository root
- WHEN the probe's cache key and fingerprint match
- THEN the preflight probe MUST treat that default root-relative cache file as authoritative

#### Scenario: Markdown reference-label policy step has cache identity

- GIVEN changed-scope policy materializes the Markdown reference-label validation step
- AND the previous successful cache entry matches the selected Markdown paths, validator module, and
  native Markdown policy file
- WHEN the policy runner evaluates preflight cache hits
- THEN the reference-label step MAY be skipped as a reported cache hit
- AND a change to `.config/tooling/repo/doc_native_markdown.toml` or the reference-label validator
  MUST force the step to execute again
- AND the step MUST keep the same diagnostics and command behavior as
  `di-effect docs check content reference-labels`

#### Scenario: strict quality profiles apply to governance proof doubles

- GIVEN a focused unit test uses fake callables to prove a governance cache, scanner, or policy
  runtime path
- WHEN full publication policy runs strict quality profiles over that changed proof asset
- THEN fake `*args` and `**kwargs` signatures MUST remain typed
- AND callable values recovered from generic keyword payloads MUST use explicit typed recovery
- AND the proof lane MUST NOT add a strict-audit exception for the test double

### Requirement: Lazy Policy State Remains Import-Light And Analyzer-Visible

TOML-backed policy modules used by proof lanes MUST keep import-time policy loading lazy while still
exposing their lazy module attributes to static analyzers and from-import users.

#### Scenario: importing a policy module does not parse TOML

- GIVEN a TOML-backed policy module declares lazy policy attributes
- WHEN a caller imports the module without reading one of those attributes
- THEN the module MUST NOT parse the policy TOML file
- AND the first attribute access MUST load and cache the policy values for that process

#### Scenario: lazy attributes have static declarations

- GIVEN a lazy policy module declares `_LAZY_POLICY_ATTRIBUTE_NAMES`
- WHEN mypy or ty analyzes a caller that imports one of those module attributes
- THEN the attribute MUST be statically visible to the analyzer
- AND the declaration MUST NOT bind a runtime default that bypasses module `__getattr__`

### Requirement: Changed And Full Target Materialization Avoids Stale Deleted Paths

Changed and full governance target materialization MUST account for deleted paths so removed files
do not force stale file reads, stale diagnostics, or missed cleanup governance.

#### Scenario: deleted source path is represented without stale file reads

- GIVEN a changed scope contains a deleted governed source path
- WHEN policy scoped target files are materialized
- THEN the deleted path MUST remain available to checks that reason about removals
- AND file-content checks MUST NOT try to read the deleted path as an existing file

### Requirement: Hosted MCP-Sensitive Proof Lanes Use Runner-Safe Repo-Local Smoke

Hosted GitHub and GitLab policy lanes MUST prepare MCP service evidence with the repo-local MCP
smoke command before policy gates inspect service evidence.

#### Scenario: hosted policy lanes avoid Docker-only OpenSpec smoke in slim runners

- GIVEN a hosted policy lane evaluates a diff that touches OpenSpec or MCP-sensitive repository
  surfaces
- WHEN the lane prepares MCP service evidence
- THEN it MUST run `di-effect workspace mcp sync-local-clients --ensure-venv`
- AND it MUST run `di-effect workspace mcp smoke --mcp-config .ai/mcp/mcp.json --ensure-venv`
- AND it MUST NOT depend on Docker-backed OpenSpec container smoke inside the slim hosted policy
  runner

### Requirement: Pre-Push Strict Quality Audits Block Branch Publication

Protected branch publication proof lanes MUST run the full strict quality audit before remote ref
mutation when the changed range touches governance-critical repository surfaces.

#### Scenario: strict audit fails before remote mutation

- GIVEN a local branch publication targets `dev` or `master`
- AND the strict quality audit reports Ruff, Markdown, mdformat, or Vale failures
- WHEN the pre-push proof lane runs
- THEN the push MUST fail before updating the remote ref
- AND the failure output MUST identify the strict audit mode and actionable diagnostics

#### Scenario: strict audit evidence is clean before retry

- GIVEN a prior branch publication was blocked by strict quality audit failures
- AND the operator fixes the local code, test, and generated-artifact surfaces named by those
  diagnostics
- WHEN `di-effect repo check quality strict-audits --no-cache --continue-on-failure` passes
- THEN the next publication attempt MAY proceed to the remaining pre-push gates
- AND the retry MUST NOT rely on a Ruff exception or skipped strict-audit lane for a fixable code
  diagnostic

#### Scenario: strict audit rejects stale annotation and Markdown formatter residue

- GIVEN the protected publication range includes changed tests and archived OpenSpec Markdown
- WHEN the full pre-push strict-quality audit runs
- THEN Ruff annotation rules MUST reject untyped local helper functions in changed tests
- AND Markdown formatter checks MUST reject archived OpenSpec proposals that drift from the
  repository Markdown formatter
- AND both findings MUST be repaired before remote branch publication proceeds

#### Scenario: strict audit rejects governed reference-guide Markdown formatter residue

- GIVEN the protected publication range includes a governed reference guide under `docs/guides`
- AND that guide has not been normalized by `di-effect docs format markdown`
- WHEN the full pre-push strict-quality audit evaluates Markdown formatting
- THEN the publication attempt MUST fail before pushing
- AND the remediation MUST remain the repository Markdown formatter for the affected guide

#### Scenario: strict audit rejects accumulated archived OpenSpec Markdown formatter residue

- GIVEN the protected publication range includes archived OpenSpec change documents from multiple
  local task closeouts
- AND one or more archived documents have not been normalized by `di-effect docs format markdown`
- WHEN the full pre-push strict-quality audit evaluates Markdown formatting
- THEN the publication attempt MUST fail before pushing
- AND the remediation MUST remain the repository Markdown formatter for every affected archive file

### Requirement: Pre-Push Portability Imports Block Branch Publication

Local branch-publication proof lanes MUST block remote mutation before publication when changed
Python files reintroduce portability imports that conflict with the active Python runtime floor.

#### Scenario: portability import check fails before remote mutation

- GIVEN a local branch publication targets `dev` or `master`
- AND a changed file imports a typing surface from a backport module that is available from Python
  3.12 stdlib `typing`
- WHEN the full pre-push policy lane runs
- THEN the push MUST fail before updating the remote ref
- AND the failure output MUST identify the file and disallowed import

#### Scenario: portability import check passes after remediation

- GIVEN a prior branch publication was blocked by a portability import violation
- AND the changed file uses the repository-approved compatibility import
- WHEN the full pre-push policy lane runs again
- THEN the portability import check MUST pass

### Requirement: Gitleaks Uses Shared Config Across Hosted And Local Lanes

Hosted gitleaks proof lanes MUST use the gitleaks binary with `.gitleaks.toml` for both scheduled
full-repository scans and ordinary commit-range scans. The local
`di-effect repo check quality gitleaks` command MUST construct the repository pre-commit
config/stage contract and MUST provide a pre-commit-only validation mode when binary scanning is
proved by a separate lane.

#### Scenario: GitLab hosted gitleaks uses shared binary config

- GIVEN the GitLab hosted gitleaks job runs
- WHEN it invokes gitleaks
- THEN it MUST use the gitleaks binary
- AND it MUST pass `--config .gitleaks.toml`
- AND it MUST NOT invoke `pre-commit run gitleaks`

#### Scenario: GitHub hosted gitleaks uses shared binary config

- GIVEN the GitHub hosted gitleaks job runs
- WHEN it invokes gitleaks
- THEN it MUST use the gitleaks binary
- AND it MUST pass `--config .gitleaks.toml`
- AND it MUST NOT invoke `pre-commit run gitleaks`

#### Scenario: Local gitleaks command proves the same pre-commit contract

- GIVEN an operator runs `di-effect repo check quality gitleaks --skip-binary`
- WHEN the local command builds its pre-commit command
- THEN it MUST use `.pre-commit-config.yaml`
- AND it MUST target the `gitleaks` hook at the `manual` stage
- AND it MUST skip binary resolution and binary report generation

#### Scenario: Template and hook metadata drift is front-loaded

- GIVEN a hosted template, generated hosted projection, local gitleaks command, or `.gitleaks.toml`
  config path changes
- WHEN focused unit tests run
- THEN they MUST fail if hosted gitleaks no longer uses the shared binary config
- AND they MUST fail if the local gitleaks pre-commit command no longer matches the full-config
  manual-stage hook contract

### Requirement: GitLab CI Bootstrap Uses Registered Stable Runtime State

GitLab hosted and local proof lanes MUST place command-plane bootstrap shims and downloaded helper
binaries under a registered stable runtime subject instead of disposable temp state.

#### Scenario: hosted policy re-enters the command plane after policy cleanup

- GIVEN a hosted GitLab `policy` job has completed `di-effect policy run`
- AND a subsequent script block invokes another `di-effect` command
- WHEN disposable temp state has been pruned or a shell retains a resolved command path
- THEN the `di-effect` command-plane bootstrap path MUST remain executable
- AND the bootstrap path MUST live under a registered stable runtime subject such as
  `var/tools/ci/bin`
- AND it MUST NOT depend on `var/tmp/ci/bin`

#### Scenario: direct hosted helper binaries use the same stable CI bin root

- GIVEN a hosted GitLab job downloads helper binaries such as `actionlint`, `taplo`, or `gitleaks`
- WHEN subsequent job steps invoke those helpers directly or through PATH
- THEN those helpers MUST be installed under the same stable CI bin root
- AND direct helper invocations MUST NOT use `var/tmp/ci/bin`

#### Scenario: local GitLab emulator fronts the hosted bootstrap contract

- GIVEN the local GitLab emulator materializes the fast CI job
- WHEN it prepares the `di-effect` command-plane bootstrap
- THEN it MUST use the same stable CI bin root as hosted GitLab
- AND changed-scope policy gates MUST fail before remote publication if that root is not registered
  in artifact policy

### Requirement: Hosted Python Portability Lanes Stay Version-Compatible

Hosted Python portability lanes MUST bootstrap and execute with dependencies and planning behavior
that match the proof lanes that actually execute those tools. Hosted and local CI portability
matrices MUST derive their Python lane set from the runtime lanes declared by
`.config/tooling/repo/python_portability_authority.toml`. Local matrix child processes MUST execute
the canonical `di-effect test run` command-plane surface under their selected interpreter.

#### Scenario: retired Python lanes do not define active host-only dev tools

- GIVEN a historical hosted GitLab `python-portability` matrix job targets a removed runtime
  interpreter
- WHEN the job installs repo dev requirements and runs command-plane readiness checks
- THEN dependency resolution MUST NOT request packages whose declared Python support excludes the
  active interpreter
- AND readiness checks MUST NOT require those incompatible host-only tools in that lane
- AND policy modules that expose lazy TOML-backed attributes MUST prebind default attributes through
  the shared helper so import-time consumers do not depend on module-level fallback behavior

#### Scenario: command planning does not require Node

- GIVEN a Python portability lane imports docs planning code without Node or `npx` on `PATH`
- WHEN a test builds markdown command plans without executing markdownlint
- THEN the planning operation MUST return a deterministic command payload
- AND it MUST NOT terminate the Python process due to missing Node tooling

#### Scenario: runtime residue is excluded from source-boundary scans

- GIVEN a pytest-xdist portability run creates temporary directories under `var/`
- WHEN source-boundary tests scan repository Python files
- THEN the tests MUST exclude runtime residue directories
- AND concurrent cleanup of pytest temporary directories MUST NOT fail the source-boundary scan

#### Scenario: optional service imports are tested through lazy boundaries

- GIVEN a Python portability lane imports a service module whose web framework dependency is
  optional
- WHEN tests simulate the missing optional dependency
- THEN the tests MUST patch a repo-owned lazy import boundary
- AND they MUST NOT depend on incidental module-level imports such as `importlib`
- AND the module import MUST still succeed when the optional dependency is unavailable

#### Scenario: portability matrices include the active maximum Python version

- GIVEN `pyproject.toml` declares `tool.di_effect.python.min = "3.12"`
- AND it declares `tool.di_effect.python.max = "3.14"`
- WHEN hosted GitHub, hosted GitLab, local GitHub emulator, and local GitLab emulator portability
  matrix surfaces are evaluated
- THEN every portability matrix MUST include Python 3.12, Python 3.13, and Python 3.14
- AND the matrix coverage check MUST derive the expected versions from the repository Python policy
  rather than a second hand-maintained list

#### Scenario: doctor command selection accepts structural Typer groups

- GIVEN the active Typer version emits a command group with a `commands` mapping
- AND the object is not a concrete `click.Group` instance
- WHEN doctor command selection resolves the default command or a named child command
- THEN it MUST treat the object as a command group
- AND it MUST preserve the same multiple-command and unknown-command diagnostics

#### Scenario: portability policy source fixtures use the canonical policy path

- GIVEN a Python portability test proves absolute path tokens are allowed inside the policy source
- WHEN the test creates a synthetic cross-platform portability policy file
- THEN it MUST use `.config/ci/policies/cross-platform-portability.toml`
- AND hosted Python portability matrix jobs MUST NOT depend on the retired flat
  `.config/ci/cross-platform-portability.toml` path

#### Scenario: Python 3.14 excludes disabled docformatter transitive dependencies

- GIVEN the repo-owned docformatter command skips execution on Python 3.14 and newer
- WHEN the canonical dev requirements and lock are generated
- THEN `docformatter` MUST be marked for Python `>=3.12,<3.14`
- AND its `untokenize` transitive dependency MUST be excluded from Python 3.14 installation
- AND Python 3.14 portability lanes MUST NOT need to build `untokenize`

#### Scenario: portability matrices include exactly the authority-declared Python versions

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares portability lanes Python
  3.12, Python 3.13, and Python 3.14
- WHEN hosted GitHub, hosted GitLab, local GitHub emulator, and local GitLab emulator portability
  matrix jobs are evaluated
- THEN every portability matrix MUST include exactly Python 3.12, Python 3.13, and Python 3.14
- AND no non-portability default job MAY use Python 3.13 or Python 3.14 as its default runtime

#### Scenario: local matrix binds each selected interpreter through the command plane

- GIVEN di-effect test matrix resolves a selected Python executable for one portability lane
- WHEN it invokes the canonical di-effect test run command-plane surface
- THEN the child environment MUST bind DI_EFFECT_PYTHON to that selected executable
- AND it MUST set DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1 only for the bounded matrix child process
- AND the child test run MUST execute under the selected interpreter rather than the canonical host
  wrapper interpreter

### Requirement: Emulator Bootstrap Warnings Are Owned Or Classified

Local emulator proof lanes MUST make repo-owned bootstrap warnings actionable before remote
publication, and MUST NOT hide command failures while suppressing known legacy-tool noise.

#### Scenario: legacy pip root warning is handled without masking failures

- GIVEN a GitLab local or hosted retired interpreter lane upgrades or installs packages as root
- AND the active pip does not support `--root-user-action=ignore`
- WHEN the CI bootstrap invokes pip through the repo-owned install wrapper
- THEN the known pip root-user warning line MUST NOT remain as unclassified proof-lane noise
- AND non-root-warning stderr MUST still be emitted
- AND the wrapper MUST return pip's original exit code

#### Scenario: empty cache directories use visible GitLab sentinels

- GIVEN a hosted GitLab job starts with empty pip, uv, and Node archive cache directories
- WHEN the CI bootstrap prepares repo-local cache paths
- THEN the bootstrap MUST seed those cache directories with GitLab-matchable non-hidden sentinel
  entries before GitLab cache upload
- AND cleanup-capable jobs MUST re-seed those cache directories after the job script and before
  GitLab archives caches
- AND the job MUST NOT emit repo-owned `no matching files` warnings for those cache paths

#### Scenario: changed-only artifact directories remain uploadable

- GIVEN a hosted GitLab proof lane declares an artifact directory
- AND the lane can legitimately produce no files because changed-only scope skipped optional output
  generation
- WHEN the job reaches `after_script`
- THEN it MUST finalize declared artifact directories with GitLab-matchable non-hidden placeholder
  entries before GitLab uploads artifacts
- AND the job MUST NOT emit repo-owned `no matching files` warnings for those declared artifact
  paths

### Requirement: Hosted GitLab Proof Lanes Bootstrap Dependencies Through Shared Cache-Aware Helpers

Hosted GitLab proof lanes MUST acquire missing system packages and secondary runtimes through
repo-owned bootstrap helpers that bound transient network failures, preserve cacheable dependency
artifacts, avoid cold Debian apt dependency for default proof-lane startup, and keep generated CI
projections aligned with the tracked template.

#### Scenario: checkout bootstrap uses the shared system package helper

- GIVEN a hosted GitLab job starts from a slim Python container without `git` or CA certificates
- WHEN the shared GitLab bootstrap detects missing system packages
- THEN it MUST invoke the repo-owned system package helper
- AND the helper MUST retry supported package managers with a bounded attempt budget
- AND the helper MUST preserve failed command exit status across retry logging and final exit
- AND the helper MUST persist apt lists and package archives under the hosted dependency cache
- AND apt index warnings such as failed fetches or ignored index files MUST be treated as retryable
  failures before package install proceeds when no restored apt list cache exists
- AND a restored apt list cache MAY be used after transient apt index warnings so warm hosted jobs
  do not fail solely because the package index endpoint is temporarily unreachable
- AND generated `.gitlab-ci.yml` and local GitLab emulator surfaces MUST preserve the same package
  bootstrap contract

#### Scenario: Node runtime bootstrap prefers a verified dependency cache artifact

- GIVEN a hosted GitLab job requires Node/npm for docs, pre-commit, architecture, or LikeC4 proof
- WHEN the requested Node major is not already available
- THEN CI bootstrap MUST prefer the official Node Linux binary archive cached under `var/cache/node`
- AND the archive MUST be verified against the official `SHASUMS256.txt` before extraction
- AND extracted `node`, `npm`, and `npx` executables MUST be linked into the stable CI tool bin
- AND NodeSource apt installation MAY remain only as a fallback path
- AND hosted GitLab dependency cache MUST persist the Node archive cache separately from policy
  result caches

#### Scenario: old Git apply options are detected before handoff fails

- GIVEN a hosted or container Git binary does not support `git apply --allow-empty`
- WHEN task handoff applies a patch payload
- THEN the runtime MUST retry with the older supported option set
- AND the fallback MUST be covered by unit tests rather than patched at the caller

#### Scenario: stale worktree metadata is normalized before closeout audit

- GIVEN `git worktree list` references a worktree path that no longer exists
- WHEN closeout or primary-worktree status resolves task worktrees
- THEN the missing path MUST be classified as prunable or ref-only without running git commands in
  the missing directory

#### Scenario: default proof lanes start from an apt-independent Python runtime image

- GIVEN a hosted GitLab default proof lane starts on the active runtime floor
- WHEN the job reaches shared checkout bootstrap
- THEN the default hosted image MUST already provide `git`, `curl`, and CA certificates
- AND the checkout bootstrap MUST invoke the shared system-package helper only for missing tools
- AND Debian apt availability MUST NOT be a cold precondition before repo validation can start
- AND the Python portability matrix MUST remain on `python:${PYTHON_VERSION}` lanes for 3.12, 3.13,
  and 3.14

#### Scenario: checkout bootstrap uses the shared system package helper as fallback

- GIVEN a hosted GitLab job starts without `git` or CA certificates
- WHEN the shared GitLab bootstrap detects missing system packages
- THEN it MUST invoke the repo-owned system package helper
- AND the helper MUST retry supported package managers with a bounded attempt budget
- AND the helper MUST preserve failed command exit status across retry logging and final exit
- AND the helper MUST persist apt lists and package archives under the hosted dependency cache
- AND apt index warnings such as failed fetches or ignored index files MUST be treated as retryable
  failures before package install proceeds when no restored apt list cache exists
- AND a restored apt list cache MAY be used after transient apt index warnings so warm hosted jobs
  do not fail solely because the package index endpoint is temporarily unreachable
- AND generated `.gitlab-ci.yml` and local GitLab emulator surfaces MUST preserve the same package
  bootstrap contract

#### Scenario: Node runtime bootstrap avoids unconditional system package installation

- GIVEN a hosted GitLab job requires Node/npm for docs, pre-commit, architecture, or LikeC4 proof
- AND `curl` and CA certificates are already available in the job image
- WHEN the requested Node major is not already available
- THEN CI bootstrap MUST prefer the official Node Linux binary archive cached under `var/cache/node`
- AND it MUST NOT invoke system package installation for already available `curl` or CA certificates
- AND the archive MUST be verified against the official `SHASUMS256.txt` before extraction
- AND extracted `node`, `npm`, and `npx` executables MUST be linked into the stable CI tool bin
- AND NodeSource apt installation MAY remain only as a fallback path
- AND hosted GitLab dependency cache MUST persist the Node archive cache separately from policy
  result caches

#### Scenario: ShellCheck runtime bootstrap prefers cached official binaries

- GIVEN hosted pre-commit needs the system `shellcheck` binary
- WHEN ShellCheck is not already on `PATH`
- THEN CI bootstrap MUST prefer the official Linux ShellCheck release archive cached under
  `var/cache/shellcheck`
- AND the installed binary MUST be linked into the stable CI tool bin before pre-commit hooks run
- AND apt or apk package installation MAY remain only as a fallback path
- AND hosted GitLab dependency cache MUST persist the ShellCheck archive cache separately from
  policy result caches

#### Scenario: Mermaid browser bootstrap is selected only for Mermaid render risk

- GIVEN a fast hosted GitLab diff changes CI bootstrap files without changing Mermaid render config,
  Mermaid render implementation, docs policy Mermaid runtime, or Markdown Mermaid content
- WHEN Mermaid browser bootstrap evaluates the changed paths
- THEN it MUST skip Chromium installation
- AND generic `.config/ci` changes MUST NOT force an apt browser install

### Requirement: Hook Branch Cleanup Parses Git Status Markers

Local hook branch cleanup MUST parse Git branch-list status markers before evaluating protected
branches or deletion candidates, so branches checked out by another worktree cannot produce false
branch names or warning noise.

#### Scenario: linked worktree marker is not a branch name

- GIVEN `git branch --merged` reports a protected branch with Git's `+` linked-worktree marker
- WHEN post-rewrite or post-merge branch cleanup evaluates merged local branches
- THEN the cleanup MUST strip the marker before comparing protected branch names
- AND protected branch comparison MUST use the normalized branch name
- AND it MUST NOT attempt to delete a branch named with the marker prefix

### Requirement: GitLab Local Materialization Excludes Local Git Metadata

`di-effect ci gitlab-local` MUST prevent local-only Git metadata from entering gitlab-ci-local
Docker materialization while preserving the repository working tree, staged/changed scope evidence,
and hosted-CI emulation semantics.

#### Scenario: primary checkout fsmonitor sockets stay out of copied source

- GIVEN the primary checkout has a real `.git/` directory
- AND Git fsmonitor creates a Unix socket under that directory
- WHEN `di-effect ci gitlab-local` invokes gitlab-ci-local for a Docker-backed job
- THEN the materialization rsync MUST exclude the root `.git/` directory
- AND the job MUST NOT fail before execution with `mkstempsock`
- AND the exclusion MUST be scoped to the gitlab-ci-local child process

#### Scenario: linked task worktree behavior remains supported

- GIVEN a linked `task/*` worktree has a `.git` file instead of a root `.git/` directory
- WHEN `di-effect ci gitlab-local` runs from that task worktree
- THEN local changed-scope governance facts MUST still be frontloaded into the job
- AND the task worktree MUST continue to exercise the same CI job surface as hosted emulation

#### Scenario: synthetic Git metadata repair is explicitly emulator-scoped

- GIVEN gitlab-ci-local materializes a linked task worktree without hosted-style Git metadata
- WHEN the GitLab bootstrap evaluates whether to repair synthetic Git metadata
- THEN `di-effect ci gitlab-local` MUST expose an explicit local-emulator marker to the job
- AND the template MAY repair synthetic metadata only when that marker is present or the checkout
  carries linked-worktree metadata
- AND real hosted CI MUST fail closed when Git metadata is missing without the local-emulator marker

### Requirement: Single-Writer Remediation Diagnostics

Single-writer checks MUST remain read-only, MUST use active writer leases as the blocking authority
for checkout mutation, MUST expose the canonical writer-conflict runtime surface without retired
session-conflict compatibility aliases, and MUST provide remediation guidance that distinguishes
safe session migration from stale-session cleanup.

#### Scenario: single-writer diagnostics classify sessions

- GIVEN multiple local agent app-server processes are visible for one checkout
- WHEN single-writer validation runs
- THEN the report MUST distinguish the current process ancestry from other active sessions
- AND processes whose cwd no longer exists MUST be classified as stale
- AND the check MUST NOT terminate any process
- AND process presence alone MUST NOT be treated as a writer conflict

#### Scenario: remediation guidance avoids unsafe process termination

- GIVEN other active sessions share the checkout root
- WHEN the single-writer check reports diagnostics
- THEN the hint MUST direct operators to close or move sessions into separate linked task worktrees
  before checkout mutation
- AND stale-session cleanup MUST be described as an explicit operator action outside the check

#### Scenario: active writer leases are the blocking authority

- GIVEN more than one non-stale control-plane task lease is bound to the same checkout root
- WHEN single-writer validation runs
- THEN the check MUST fail with the conflicting task ids, agents, and checkout root
- AND the check MUST NOT delete lease files or terminate any process

#### Scenario: stale leases do not block read-only validation

- GIVEN one or more expired control-plane task leases are bound to the checkout root
- WHEN single-writer validation runs
- THEN stale leases MUST be reported as non-blocking diagnostics
- AND takeover or cleanup MUST remain an explicit operator command outside validation

#### Scenario: legacy session-conflict compatibility alias is absent

- GIVEN active control-plane runtime source exposes shared-checkout conflict helpers
- WHEN callers need mutation blocking diagnostics for one checkout
- THEN they MUST call the canonical writer-conflict helper directly
- AND active runtime source MUST NOT preserve a session-conflict compatibility alias that forwards
  to the writer-conflict helper

### Requirement: Markdownlint Proof Lanes Exclude GitLab Local Runtime Artifacts

Markdownlint proof lanes MUST exclude generated GitLab local runtime artifacts while continuing to
lint repository-authored Markdown surfaces.

#### Scenario: local CI residue stays outside markdownlint scope

- GIVEN GitLab local emulation has created files under `.gitlab-ci-local/`
- WHEN repository docs checks run markdownlint with the canonical default or strict config
- THEN markdownlint MUST ignore `.gitlab-ci-local/**`
- AND generated Docker build copies, cache archives, and third-party package README files under that
  root MUST NOT produce repository documentation findings

### Requirement: Strict Push Proof Uses Canonical Governance Surfaces

Strict push proof lanes MUST keep package-owned command result access behind canonical accessors,
MUST publish repo-owned example proof references through the public `di-effect` command plane, MUST
keep optional dependency catalog metadata aligned with tracked package release metadata, and MUST
enforce canonical text, JSON, TOML, and external decode boundaries before branch synchronization
proceeds. Strict push proof fixtures MUST also avoid retired responsible-agent alias terminology in
opportunity and skill-proof scopes so the full policy residue boundary can run as part of
publication.

#### Scenario: push proof repair clears governed drift

- GIVEN a strict branch-publication proof runs before synchronizing `dev`
- WHEN command-result, transition profile, or optional dependency metadata drift is present
- THEN the proof lane MUST fail with focused governance diagnostics
- AND the repair MUST update the canonical source of truth rather than bypassing the diagnostic
- AND the full fast pytest lane MUST pass before task closeout

#### Scenario: strict push text-boundary repair uses canonical helpers

- GIVEN a strict branch-publication proof runs before synchronizing `dev`
- WHEN governed runtime or test surfaces read JSON, write JSON, read text, open text handles, or
  decode external bytes
- THEN those surfaces MUST use the canonical stdlib, process-result, or test helper boundary instead
  of direct `json`, `Path.read_text`, `Path.open`, or best-effort `bytes.decode` calls
- AND the text-boundary proof MUST pass before task closeout

#### Scenario: skills proof repair clears TOML and text-boundary drift

- GIVEN a strict branch-publication proof evaluates the tracked skills opportunity and activation
  surfaces
- WHEN those surfaces load TOML sidecars, read skill Markdown, scan references, or write TOML test
  fixtures
- THEN production code MUST use canonical stdlib text or TOML loaders
- AND tests MUST use canonical TOML fixture helpers for TOML files
- AND portability import and text-boundary checks MUST pass before task closeout

#### Scenario: clean full policy accepts missing handoff recovery artifact

- GIVEN a Docker full-policy run has no session handoff batch under `var/reports/handoffs`
- AND `var/artifacts/handoffs/recovery_contract.json` is absent
- WHEN the full policy evaluates root artifacts
- THEN the missing recovery artifact MUST NOT fail root artifact policy
- AND the full policy MUST continue evaluating the remaining proof steps

#### Scenario: strict publication proof rejects retired alias fixtures

- GIVEN strict branch publication runs the full policy residue boundary against changed skill proof
  and opportunity tests
- WHEN test fixtures describe skill metadata, activation contracts, or relation-proof acceptance
- THEN they MUST use the current subject and primary-skill vocabulary
- AND they MUST NOT reintroduce retired responsible-agent alias markers

#### Scenario: config loaders reject retired TOML extension aliases

- GIVEN active package or tool code loads TOML configuration or TOML-like health override input
- WHEN the loader accepts repository-default config file extensions
- THEN `.toml` MUST be the only default TOML file extension
- AND the retired `.tml` extension alias MUST NOT be accepted by default loaders or active data-map
  health override routing

#### Scenario: config sections require TOML config files

- GIVEN active package or tool code loads CLI config defaults
- WHEN a config section is requested
- THEN TOML config files MUST resolve the section as a TOML table path
- AND JSON config files MUST be accepted only as top-level machine mappings
- AND non-TOML config files with a requested section MUST fail closed
- AND doctor config template/export surfaces MUST NOT generate section-scoped JSON payloads

#### Scenario: examples notebook catalog parses JSON through test helpers

- GIVEN examples notebook catalog tests inspect tracked `.ipynb` JSON documents
- WHEN the strict push text-boundary proof evaluates those tests
- THEN the tests MUST parse notebook documents through the canonical `tests._json` helper boundary
- AND they MUST NOT parse notebook files through direct `json.loads(path.read_text(...))` calls

### Requirement: Strict Push Type Proof Narrows Boundary Payloads

Strict push proof lanes MUST keep static type checks aligned with canonical runtime boundary helpers
by narrowing values after runtime guards before branch synchronization proceeds.

#### Scenario: strict push type repair keeps runtime behavior stable

- GIVEN strict branch publication runs the Python type proof over changed governance and tooling
  surfaces
- WHEN a value crosses a path, mapping, integer, bounded sequence, or optional payload boundary
- THEN the implementation MUST narrow that value before passing it to typed helper surfaces
- AND the repair MUST preserve the runtime payload semantics that existing tests cover

### Requirement: Strict Push Process Lifecycle Uses Canonical Execution Boundaries

Strict push proof lanes MUST route process execution in changed repo surfaces through canonical
command execution helpers instead of direct process primitives.

#### Scenario: strict push process repair preserves git probe semantics

- GIVEN a changed repo surface needs a bounded local git probe during read-only projection
- WHEN strict branch publication evaluates process lifecycle governance
- THEN the probe MUST execute through the canonical process command boundary
- AND unsuccessful probes MUST preserve the caller's existing failure semantics

### Requirement: Strict Push Import Style Uses Direct Module Namespace Imports

Strict push proof lanes MUST bind module namespaces with direct full-module imports when a local
alias represents a module namespace, while reserving `from ... import ...` forms for symbols or
allowed relative same-package imports.

#### Scenario: strict push import-style repair preserves aliases

- GIVEN a changed test or repo surface imports a module namespace for monkeypatching or CLI
  invocation
- WHEN strict branch publication evaluates import-style governance
- THEN the module namespace MUST be imported with its full module path
- AND any existing local alias MAY be preserved when callers depend on that alias

#### Scenario: transition readiness test binds CLI module namespace

- GIVEN a changed transition-readiness test imports the readiness CLI module namespace for direct
  invocation or monkeypatching
- WHEN strict branch publication evaluates import-style governance
- THEN the test MUST bind that namespace with
  `import di_effect_tooling.repo.transition_packs.readiness.cli as readiness_cli`
- AND it MUST NOT bind that namespace through
  `from di_effect_tooling.repo.transition_packs.readiness import cli as readiness_cli`

#### Scenario: task-convergence tests bind awareness module namespaces directly

- GIVEN a changed task-convergence test imports the awareness task-report module namespace for
  direct calls
- WHEN strict branch publication evaluates import-style governance
- THEN the test MUST bind that namespace with
  `import di_effect_cli.control_plane.state.analysis.awareness._task_reports as _task_reports`
- AND it MUST NOT bind that namespace through
  `from di_effect_cli.control_plane.state.analysis.awareness import _task_reports`

#### Scenario: strict push test imports bind reported module namespaces directly

- GIVEN full pre-push import-style governance reports a test module namespace imported through a
  parent package projection
- WHEN the test still needs that namespace alias for direct calls or monkeypatching
- THEN the test MUST bind the namespace with a direct full-module import
- AND the existing local alias MAY be preserved when callers depend on that alias

### Requirement: Strict Push Convergence Shape Avoids Private Passthrough Helpers

Strict push proof lanes MUST keep changed convergence-sensitive surfaces free of private helpers
that only forward to canonical callables without adding policy, validation, or payload behavior.

#### Scenario: strict push convergence repair calls canonical selector directly

- GIVEN a changed repo surface needs transition-pack selection
- WHEN strict branch publication evaluates convergence-shape governance
- THEN the surface MUST call the canonical transition-pack selector directly
- AND local private helpers MUST add behavior before they are retained

#### Scenario: completion claims call canonical ref helpers directly

- GIVEN a changed completion-claims projection needs to test whether a local task branch ref exists
- WHEN strict branch publication evaluates convergence-shape governance
- THEN the projection MUST call the canonical `git_ref_exists` helper directly
- AND it MUST NOT retain a private helper that only forwards to that canonical callable

### Requirement: Strict Push Command Text Uses Command-Plane Registry Builders

Strict push proof lanes MUST derive public command display text in changed command surfaces from the
tracked command-plane registry rather than hard-coded command strings.

#### Scenario: strict push command-literal repair keeps parser text registered

- GIVEN a changed command surface needs default parser command text
- WHEN strict branch publication evaluates command-literal governance
- THEN that command text MUST be built from the registered semantic tool id
- AND the public command path MUST remain synchronized with the command-plane registry

#### Scenario: transition workcell parser text uses registry builder

- GIVEN `di-effect repo transition workcell` is registered as semantic tool id
  `repo.transition.workcell`
- WHEN the transition workcell CLI prepares its default parser command name
- THEN it MUST build the display text from the command-plane registry builder for that tool id
- AND it MUST NOT hard-code the public command string in the command surface

#### Scenario: agentic transition command text uses registry builders

- GIVEN agentic long-run and transition-pack command surfaces are registered on the command plane
- WHEN parser defaults or bounded context payloads expose public command text
- THEN they MUST build that text from the registered semantic tool id
- AND full command-literal governance MUST pass without command-text exceptions for those surfaces

#### Scenario: transition continuation payload command text uses registry builders

- GIVEN transition explain, plan, template, or readiness payloads expose registered public command
  invocations as next actions or context refs
- WHEN those payloads render command text for humans or agents
- THEN the command text MUST be built from the registered semantic tool id
- AND manual string assembly MUST NOT be the source of public command truth

### Requirement: Strict Push Changed Tests Preserve Result And Parser Boundaries

Strict push changed-tests lanes MUST keep process result inspection behind canonical accessors and
MUST keep tests that replace cached temporal parser dependencies isolated from later tests.

#### Scenario: changed-tests repair keeps boundaries deterministic

- GIVEN a strict branch publication reaches the changed-tests fast lane
- WHEN tests exercise timed command probes or temporal parser replacement
- THEN command result fields MUST be read through canonical accessors
- AND parser replacement tests MUST clear cached parser state before later temporal casts execute

### Requirement: Governance Proof Commands Use Explicit Process Owners

Governance filesystem proof lanes that execute local proof commands MUST route raw process
primitives through one package-local explicit process owner, MUST keep proof selection and evidence
writing outside that process owner, and MUST keep lifecycle audit enforcement strict for direct
process primitive use outside approved owner surfaces.

#### Scenario: proof runner delegates command execution to the process owner

- GIVEN `CommandProofRunner` runs an explicit proof command
- WHEN it executes the command
- THEN the filesystem proof adapter MUST delegate raw process execution to the governance filesystem
  process owner
- AND the proof adapter MUST preserve the command-result evidence schema, command text, return code,
  stdout, stderr, and timeout marker behavior
- AND root path references passed to that owner MUST be typed as filesystem path references rather
  than arbitrary objects
- AND the governance package MUST NOT import `di_effect_tooling` to execute the command

#### Scenario: process lifecycle audit allows only the explicit governance owner

- GIVEN the process-lifecycle audit scans governance package files
- WHEN a raw subprocess or OS process primitive appears outside the explicit governance filesystem
  process owner
- THEN the audit MUST report the direct process primitive
- AND the audit MAY allow the explicit governance filesystem process owner as a runtime owner
  without weakening process-lifecycle checks for other files

### Requirement: Promotion Readiness Uses Allowed Observation Boundaries

Promotion-readiness checks MUST gather git workspace facts and host-environment readiness through
allowed process or command-plane observation boundaries rather than direct imports from disallowed
module scopes. When strict readiness checks run, the gate graph MUST include generated-artifact,
OpenSpec, whitespace, changed-test, changed-scope Markdown format, and module-dependency contract
preflight checks so common strict-push repair loops are exposed before publication. When operators
explicitly request proof recording, the command MUST persist only a bounded latest evidence artifact
for the evaluated promotion state.

#### Scenario: promotion readiness avoids direct git and host-env module edges

- GIVEN `di-effect repo autonomy promotion-readiness` builds its readiness payload
- WHEN it observes branch, dirty state, upstream, or host-env readiness
- THEN it MUST use allowed process or command-plane boundaries for those observations
- AND `repo.autonomy` MUST NOT import disallowed git or host-env runtime modules for that payload
- AND the payload MUST remain read-only and fail-closed when those observations fail

#### Scenario: auxiliary env-doctor drift does not block ready host env

- GIVEN the host environment doctor emits canonical key-value fields with `status=ready`,
  `command_status=ready`, `requirements_status=ready`, and a Python path
- AND the doctor exits non-zero because of auxiliary local IDE or MCP drift outside the host env
- WHEN promotion readiness interprets host-environment readiness
- THEN it MUST treat the host env as ready for read-only gate execution
- AND it MUST retain the auxiliary drift as an issue without adding `host-env-not-ready`

#### Scenario: promotion readiness includes late strict-push repair gates

- GIVEN `di-effect repo autonomy promotion-readiness --run-checks --strict` runs
- AND changed Markdown targets exist in the promotion scope
- WHEN it builds the strict preflight gate graph
- THEN the graph MUST include a changed-scope Markdown format gate
- AND the graph MUST include a module-dependency contract gate
- AND failed rows MUST include remediation commands operators can run before strict push

#### Scenario: explicit promotion-readiness proof recording is bounded

- GIVEN `di-effect repo autonomy promotion-readiness --run-checks --record-proof` runs
- WHEN the command finishes its readiness payload
- THEN it MUST write one bounded proof record artifact under the autonomy artifact namespace
- AND the artifact MUST include schema, stage, root, primary root, promotion root, workspace head,
  dirty state, verdict, blocker ids, required actions, evidence refs, and compact gate rows
- AND it MUST NOT record full command transcripts or run provider, mutation, rollback, or branch
  operations

#### Scenario: proof recording requires explicit checks

- GIVEN `di-effect repo autonomy promotion-readiness --record-proof` runs without `--run-checks`
- WHEN the command builds its payload
- THEN it MUST NOT write a proof artifact
- AND the payload MUST remain fail-closed with an explicit proof-recording skip reason

### Requirement: Host Env Entry Surface Reuses Prepared Primary Worktree Runtime

Linked task worktrees MUST reuse the primary checkout's import-ready canonical pixi Python before
preparing duplicate task-local host environments. This reuse MUST preserve the current checkout's
`PYTHONPATH`, MUST remain local-only, and MUST fail closed instead of syncing requirements into the
shared primary environment through a task checkout.

#### Scenario: linked task worktree reuses import-ready primary env

- GIVEN the current checkout is a linked task worktree
- AND the primary `dev` worktree has an import-ready canonical pixi Python
- AND the task worktree does not have a local canonical pixi Python
- WHEN the `di-effect` entry surface resolves its interpreter
- THEN it MUST use the primary worktree interpreter
- AND it MUST keep package imports pointed at the task worktree sources
- AND it MUST NOT run pixi or pip to prepare a duplicate task-local host environment

#### Scenario: stale shared env fails closed

- GIVEN the current checkout is a linked task worktree
- AND the primary worktree interpreter exists but is not import-ready for the task checkout
- WHEN the `di-effect` entry surface resolves its interpreter
- THEN it MUST fail with an explicit primary-env remediation
- AND it MUST NOT mutate the shared primary environment from the task checkout

### Requirement: Strict Promotion Preflight Is Classified

Strict promotion preflight MUST expose stable failure families and local artifact sink posture so
agents can repair repeated strict-push blockers before publication.

#### Scenario: promotion-readiness gate rows carry failure classes

- GIVEN promotion-readiness evaluates strict-push precursor gates
- WHEN a gate row is emitted
- THEN the row MUST include a stable failure class such as generated-artifact, openspec-lifecycle,
  markdown-format, dependency-contract, whitespace, or changed-tests
- AND the summary MUST expose the distinct failed classes without embedding full command output

#### Scenario: local artifact sinks are visible before strict push

- GIVEN a strict-push precursor graph includes generated artifacts under `var/artifacts`
- WHEN promotion-readiness builds its payload
- THEN the payload MUST include a bounded local artifact sink summary with sink count, missing sink
  count, missing refs, and bootstrap commands
- AND missing local sinks MUST remain advisory until the corresponding read-only check fails

#### Scenario: handoff recovery participates in the shared promotion graph

- GIVEN strict promotion-readiness builds its generated-artifact and proof gate graph
- WHEN handoff recovery contract posture is required by policy or delegation recovery checks
- THEN the graph MUST include the handoff recovery contract generator and checker as a normal
  promotion-readiness gate
- AND the gate MUST carry a stable failure class and remediation command like other local artifact
  checks

#### Scenario: local proof and report sinks are visible before strict push

- GIVEN promotion-readiness builds its local setup posture
- WHEN proof or report roots are missing in a fresh linked task worktree
- THEN the payload MUST expose those surfaces as advisory setup work with repo-owned repair commands
- AND the readiness verdict MUST remain governed by explicit strict gates and proof freshness rather
  than by hidden local directory assumptions

### Requirement: Promotion Readiness Runs Strict Quality Audit Gate

Promotion-readiness strict checks MUST include the same strict quality audit surface that protected
branch pre-push uses so Ruff, Markdown, mdformat, Vale, and archived OpenSpec Markdown formatter
failures are visible before remote publication starts.

#### Scenario: publication readiness catches full-profile strict quality failures

- GIVEN `di-effect repo autonomy promotion-readiness --stage publication --run-checks --strict` runs
- WHEN it builds the strict preflight gate graph
- THEN the graph MUST include `di-effect repo check quality strict-audits --cache`
- AND failed strict quality audit rows MUST include a failure class and remediation command

#### Scenario: strict quality audit remains read-only from readiness

- GIVEN promotion-readiness runs the strict quality audit gate
- WHEN the gate command evaluates the repository
- THEN promotion-readiness MUST treat it as a read-only check command
- AND generated-artifact repair, Markdown formatting, or Ruff fixes MUST remain explicit operator
  actions outside the readiness payload

#### Scenario: protected publication catches archived OpenSpec Markdown format drift

- GIVEN protected branch pre-push runs the full-policy strict quality audit before remote mutation
- AND an archived OpenSpec proposal has Markdown formatter drift
- WHEN the strict quality audit evaluates Markdown formatting
- THEN the publication attempt MUST fail before pushing
- AND the remediation MUST remain the repository Markdown formatter for the affected archive file

### Requirement: Promotion Readiness Runs Full Policy Gate

Promotion-readiness strict checks MUST include the same full policy profile that protected branch
pre-push uses so documentation governance, repository policy, and other full-profile failures are
visible before remote publication starts.

#### Scenario: publication readiness catches full policy failures

- GIVEN `di-effect repo autonomy promotion-readiness --stage publication --run-checks --strict` runs
- WHEN it builds the strict preflight gate graph
- THEN the graph MUST include `di-effect policy run --mode full`
- AND failed full policy rows MUST include a failure class and remediation command

#### Scenario: full policy gate remains read-only from readiness

- GIVEN promotion-readiness runs the full policy gate
- WHEN the gate command evaluates the repository
- THEN promotion-readiness MUST treat it as a read-only check command
- AND link repairs, generated-artifact repair, or policy implementation fixes MUST remain explicit
  operator actions outside the readiness payload

#### Scenario: protected publication blocks import-style drift before remote mutation

- GIVEN maintainer publication runs protected branch pre-push before updating remote branches
- AND full policy reports import-style drift in changed or governed tests
- WHEN the publication attempt evaluates local gates
- THEN the push MUST fail before remote mutation
- AND the repair MUST preserve runtime behavior while using direct full-module namespace imports

### Requirement: Stage Gates Project From One Promotion Graph

Promotion readiness, task closeout, publication, and strict push MUST be described as stage
projections of one gate graph where possible, so late failures move earlier without splitting policy
ownership.

#### Scenario: convergence payload names the shared gate source

- GIVEN the execution capsule builds Tao convergence posture
- WHEN it summarizes promotion-readiness gates
- THEN it MUST name promotion readiness as the shared gate source
- AND it MUST expose task-closeout, publication, and strict-push as stage projections over that
  source

#### Scenario: full policy remains left-shifted

- GIVEN the promotion gate graph includes full policy
- WHEN the convergence payload summarizes strict publication readiness
- THEN it MUST include `policy-full` among the gate ids
- AND it MUST treat strict-push surprise as a residual to move earlier, not a separate push-only
  workflow

#### Scenario: strict-push repair loop is projected before publication

- GIVEN strict push would run policy, changed tests, hosted CI template sync, and local artifact
  checks
- WHEN promotion-readiness runs with checks and proof recording
- THEN the resulting proof SHOULD be sufficient for the execution capsule to recommend direct strict
  push without another discovery loop
- AND any remaining blocker MUST be classified by gate id, failure class, or local setup posture

### Requirement: Strict Pre-Push Timing Budgets Distinguish Jitter From Regression

Strict pre-push timing enforcement MUST continue to fail material timing regressions, but MUST NOT
turn a successful proof run into a failed publication solely because elapsed time exceeds a timing
budget by bounded local scheduler jitter. Triggered full-policy publication work MUST use a
dedicated timing stage and budget row so retained telemetry can distinguish protected full-policy
latency from ordinary serial routing latency.

#### Scenario: strict pre-push tolerates bounded timing jitter

- GIVEN strict pre-push has completed all runnable proof gates successfully
- AND one timing stage exceeds its configured budget by less than the governed jitter tolerance
- WHEN hook timing finalization evaluates budget enforcement
- THEN the hook MUST NOT fail solely for that bounded timing overrun
- AND the timing payload MUST continue to preserve measured stage durations for performance analysis

#### Scenario: strict pre-push still fails material timing overruns

- GIVEN strict pre-push has completed all runnable proof gates successfully
- AND one timing stage exceeds its configured budget by more than the governed jitter tolerance
- WHEN hook timing finalization evaluates budget enforcement
- THEN the hook MUST fail due to timing budget enforcement
- AND the failure output MUST identify the exceeded stage and configured budget

#### Scenario: full policy publication uses a dedicated timing budget

- GIVEN `.githooks/pre-push` plans the triggered full policy publication gate
- WHEN hook timing telemetry is finalized for that run
- THEN the full policy step elapsed time MUST be accumulated under `policy_full`
- AND budget checks MUST include a dedicated `policy_full` row
- AND ordinary serial routing work MUST remain under `serial_steps`

### Requirement: Python 3.12 Epoch Optional Pydantic Proof Lanes Use Current Family Only

Hosted and local optional pydantic proof lanes in the Python 3.12 terminal epoch MUST generate,
install, and execute terminal `optional-pydantic{,-profile}` groups and MUST NOT retain
version-suffixed optional Pydantic requirement, lock, install, or hosted CI proof surfaces.

#### Scenario: optional pydantic artifact generation omits versioned split groups

- GIVEN optional requirement artifacts are generated from package extras
- WHEN the generator writes pydantic proof inputs
- THEN it MUST write the base `optional-pydantic` group and profile groups
- AND it MUST NOT write version-suffixed optional Pydantic requirement files

#### Scenario: hosted pydantic smoke rejects historical split groups

- GIVEN a hosted optional pydantic smoke script receives a group and lockfile
- WHEN the group uses a version-suffixed optional Pydantic name
- THEN the script MUST reject the invocation before installing dependencies

### Requirement: Changed-Scope Proof Graph Pilots Produce Replayable Comparison Evidence

Changed-scope proof graph pilots MUST publish repo-owned artifact packets and advisory
proof-delivery contract packs that compare candidate backend-selected proof closure against the
current repo-local changed-scope baseline before a backend can move beyond advisory status.

#### Scenario: pilot declares the subject artifact packet

- GIVEN a changed-scope proof graph pilot for `repo.policy.changed_scope`
- WHEN the pilot is prepared for advisory execution
- THEN it MUST declare a SubjectCard, RoleMembrane, RuleArtifact, ProofSeed, EvidenceBundle, and
  AgentCapsule
- AND those artifacts MUST keep subject identity, policy meaning, package ownership, Python epoch
  truth, and Chronicle facts outside backend-native metadata

#### Scenario: candidate proof graph is compared with repo-local baseline

- GIVEN the repo-local changed-scope planner emits selected policy gates, selected tests, and
  skipped-target explanations
- WHEN a candidate proof graph backend emits its own selected closure for the same changed scope
- THEN the pilot MUST record both closures in one comparison evidence bundle
- AND the bundle MUST include selected targets, selected tests, skipped targets, false positives,
  false negatives, and rollback path

#### Scenario: false negatives block promotion

- GIVEN a candidate backend misses a policy gate, target, or test selected by the repo-local
  baseline
- WHEN the comparison report is evaluated
- THEN the candidate MUST remain study or advisory
- AND the report MUST identify the missed baseline item before any promotion decision continues

#### Scenario: repo-local planner remains rollback path

- GIVEN the candidate backend fails, is unavailable, or is rejected
- WHEN changed-scope proof execution continues
- THEN the repo-local changed-scope planner MUST remain executable
- AND no public command MAY require the candidate backend for proof closure

#### Scenario: proof delivery contract pack joins Pants and Dagger membranes

- GIVEN a changed-scope proof-delivery pilot is prepared
- WHEN the contract pack is built
- THEN it MUST include a Pants proof-selection handler membrane
- AND it MUST include a Dagger proof-delivery handler membrane
- AND both membranes MUST keep support status at target-design
- AND semantic authority MUST remain in repo-owned ProofGraphIR, TransitionPlanIR, evidence, and
  Chronicle facts

#### Scenario: proof graph false negatives block advisory promotion

- GIVEN the Pants candidate closure misses a policy gate, target, skipped target, or test selected
  by the repo-local baseline
- WHEN the proof-delivery contract pack evaluates promotion
- THEN advisory promotion MUST be blocked
- AND the blocker list MUST identify proof graph false negatives
- AND runtime activation MUST remain forbidden

#### Scenario: missing delivery parity blocks advisory promotion

- GIVEN the Pants proof graph comparison has no false negatives
- AND Dagger delivery evidence parity has not been proven
- WHEN the proof-delivery contract pack evaluates promotion
- THEN advisory promotion MUST be blocked
- AND runtime activation MUST remain forbidden

#### Scenario: advisory success is not runtime activation

- GIVEN the proof graph comparison has no false negatives
- AND Dagger delivery evidence parity is proven
- WHEN the proof-delivery contract pack evaluates promotion
- THEN advisory promotion MAY pass
- AND runtime activation MUST remain forbidden

### Requirement: Changed-Scope Proof Graph Uses Reviewed Authority Keys

Changed-scope proof graph packets MUST use reviewed structured authority identifiers for repo-owned
rule artifact authority refs.

#### Scenario: rule artifact authority key is reviewed

- GIVEN a changed-scope proof graph packet emits a RuleArtifact section
- WHEN the packet names the repo-owned rule artifact authority
- THEN the key MUST be `canonical_authority_ref`
- AND the packet MUST NOT expose unreviewed generic owner suffix keys

### Requirement: Promotion Readiness Mirrors Strict Markdown Format Checks

Promotion-readiness strict gates MUST check changed Markdown targets with the same stale-cache
posture as strict-push full policy.

#### Scenario: strict Markdown readiness is uncached

- GIVEN promotion-readiness builds strict publication gates with changed Markdown targets
- WHEN the strict Markdown format gate is materialized
- THEN the gate command MUST run `docs check quality markdown-format` without `--cache`
- AND the remediation command MUST remain `docs format markdown --include-ssot`

### Requirement: Execution Capsule Exposes Effective Fresh-Proof Readiness

The execution capsule MUST distinguish raw fail-closed readiness payload status from effective
strict-push readiness proven by a fresh passing promotion proof.

#### Scenario: fresh proof closes checks-not-run blocker

- GIVEN the raw promotion-readiness payload is blocked only because checks were not run in the
  read-only capsule projection
- AND the latest promotion proof is fresh, passed, and promotion-ready
- WHEN the execution capsule summarizes publication readiness
- THEN the capsule MUST expose effective promotion readiness as ready
- AND unresolved effective blockers MUST be empty

### Requirement: Hosted CI Heavy Lanes Are Path-Aware And Non-Serialized

Hosted CI proof lanes MUST preserve an always-on safety floor while allowing heavyweight lanes to
avoid unrelated startup work and artificial policy-stage serialization.

#### Scenario: GitLab heavy lanes skip unrelated push diffs before runner startup

- GIVEN a hosted GitLab push or merge-request pipeline changes only paths outside a heavyweight
  lane's declared impact scope
- WHEN GitLab creates the pipeline
- THEN the heavyweight lane MUST be excluded by job-level path rules before runner startup
- AND `policy`, `precommit`, and `gitleaks` MUST remain present as the always-on safety floor

#### Scenario: GitLab conservative sources run full heavy proof

- GIVEN a hosted GitLab schedule, manual/API/triggered run, or tag pipeline
- WHEN GitLab evaluates heavyweight lane rules
- THEN the heavyweight lanes MUST run without depending on changed-path matches
- AND this conservative behavior MUST remain visible in the hosted YAML

#### Scenario: GitLab independent heavy lanes do not wait for policy stage completion

- GIVEN a hosted GitLab heavyweight lane does not consume policy artifacts
- WHEN the pipeline is created for an in-scope diff
- THEN the lane MAY start immediately through an explicit empty `needs` dependency set
- AND stage ordering MUST remain descriptive rather than a hidden dependency contract

#### Scenario: GitHub independent proof lanes avoid policy-only dependencies

- GIVEN a hosted GitHub proof lane does not consume policy artifacts
- WHEN the workflow is created
- THEN the lane MUST NOT declare `needs: policy` solely for sequencing
- AND same-ref obsolete workflow runs MAY be cancelled to reduce stale CI load

#### Scenario: Hosted Python bootstrap prefers tracked locks

- GIVEN a hosted Python proof lane runs on an interpreter compatible with the tracked dev lock
- WHEN the lane installs repository dev dependencies
- THEN it SHOULD install from `.config/requirements/requirements-dev.lock`
- AND runtime readiness checks MUST still validate the command-plane toolchain after installation

#### Scenario: hosted jobs declare bounded time budgets

- GIVEN hosted GitHub or GitLab proof jobs are generated from tracked templates
- WHEN a job runs on a shared hosted runner
- THEN the job MUST declare an explicit timeout budget appropriate to that lane
- AND the timeout budget MUST NOT replace the lane's normal proof command

#### Scenario: GitHub diff-aware lanes fetch full history

- GIVEN a GitHub hosted proof lane resolves base and head refs for diff-aware checks
- WHEN checkout runs before repository commands
- THEN the checkout step MUST fetch full history
- AND the lane MUST keep using repository-owned diff and policy commands after checkout

#### Scenario: hosted test lanes feed advisory quality from coverage JSON

- GIVEN hosted GitHub or GitLab test lanes run the general repository test command
- WHEN the test command completes
- THEN it MUST write coverage JSON for downstream advisory quality checks
- AND the advisory quality command MUST consume that coverage JSON without turning the general test
  lane into the repository-wide coverage fail-under gate

#### Scenario: tox lint delegates to repo-owned quality wrappers

- GIVEN an operator runs the `tox` lint environment
- WHEN lint commands execute
- THEN Ruff and mypy MUST run through `di-effect repo check quality` wrappers
- AND direct tool entrypoints MUST NOT become a second lint authority for tox

#### Scenario: rollout runtime tox matrix uses the command plane

- GIVEN autonomy full-rollout command projection includes the runtime tox matrix lane
- WHEN it builds the executable command row for that lane
- THEN the row MUST use the registered `di-effect test tox-matrix` command-plane surface
- AND rollout automation MUST NOT call bare `tox` as a second matrix entrypoint

#### Scenario: command-literal policy rejects public bare tox commands

- GIVEN active command guidance, root execution config, OpenSpec material, or skills mention the
  runtime tox matrix lane
- WHEN `di-effect repo check policy command-literals` runs
- THEN it MUST reject public bare `tox` command invocations, including Markdown command-table cells,
  as noncanonical command-plane entrypoints
- AND the package-owned tox-matrix runtime MAY call tox internally inside its Docker cell
  implementation

#### Scenario: quality wrapper baselines remove retired broad ignores

- GIVEN repository-owned mypy quality wrappers evaluate the active Python 3.12+ codebase
- WHEN mypy configuration is maintained
- THEN broad historical ignore patterns MUST be removed when the current dependency stack no longer
  needs them
- AND remaining ignore entries MUST be targeted to currently untyped third-party modules

### Requirement: Policy Feedback Loops Front-Load Deterministic Blockers

Policy execution MUST place cheap deterministic drift, evidence, formatting, and import-style checks
before slower proof groups when those checks are selected, without removing downstream required
checks from the run.

#### Scenario: triage group is listed before slower policy groups

- GIVEN `di-effect policy run --profile full-cached --list --json` materializes the selected policy
  graph
- WHEN the graph is rendered for operators or automation
- THEN the first group MUST be `Triage`
- AND downstream required groups MUST remain present in the selected graph

#### Scenario: generated artifact drift fails before slow full-policy families

- GIVEN changed inputs create package metadata, tool-list, documentation registry, DocOS, or quality
  inventory drift
- WHEN `di-effect policy run` selects the corresponding checks
- THEN those drift checks MUST run in the triage group before slower full-policy families
- AND the failure output MUST identify the concrete remediation command or governed check name

#### Scenario: evidence and text-shape blockers are early policy feedback

- GIVEN MCP service evidence, OpenSpec live-spec diff, Markdown format, or import-style checks are
  selected for a policy run
- WHEN the policy graph executes
- THEN those checks MUST run from the triage group before downstream expensive policy families
- AND a failure in those checks MUST be visible without waiting for unrelated slow groups

### Requirement: Full Policy Publication Lanes Share The Cached Full Profile

Protected publication and CI policy lanes MUST invoke full policy through one repository-owned
cached full profile that preserves full-scope semantics.

#### Scenario: strict pre-push uses the shared full cached profile

- GIVEN `.githooks/pre-push` plans its full policy publication gate
- WHEN it builds the policy command
- THEN the command MUST include `di-effect policy run --mode full --profile full-cached`
- AND the command MUST remain part of the protected publication gate before remote mutation

#### Scenario: local full CI uses the shared full cached profile

- GIVEN `di-effect ci pipeline --mode full` builds its policy stage
- WHEN it materializes the policy command
- THEN the command MUST include `--mode full --profile full-cached`
- AND the stage MUST still run the full policy lane rather than a changed-only or fast substitute

#### Scenario: hosted policy templates use the shared full cached profile

- GIVEN GitHub and GitLab CI templates are synchronized
- WHEN the hosted policy jobs are rendered
- THEN each full policy invocation MUST include `--profile full-cached`
- AND generated workflow files MUST match the tracked templates

#### Scenario: full cached policy keeps Python type checkers full-scope

- GIVEN the `full-cached` policy profile is resolved
- WHEN `di-effect policy run --profile full-cached --list --json` materializes Python quality steps
- THEN `Check mypy` and `Check ty` MUST run from full-scope commands without changed-file target
  arguments
- AND those type-checker gates MUST remain selected even when changed files are not resolved

### Requirement: Policy Profile Environment Sets Are Single-Sourced

Policy profiles MUST compose reusable named environment sets before applying profile-local
overrides, and profile resolution MUST fail closed when a referenced environment set does not exist.

#### Scenario: profile inherits reusable cache environment

- GIVEN a policy profile declares `env_sets = ["policy-cache-enabled"]`
- WHEN the profile runtime resolves its environment
- THEN it MUST include the variables from `policy-cache-enabled`
- AND profile-local environment keys MUST still override inherited keys explicitly

#### Scenario: unknown env set fails closed

- GIVEN a policy profile references an environment set that is not declared in the profile file
- WHEN `di-effect policy run` resolves that profile
- THEN profile resolution MUST fail before executing policy steps
- AND the failure MUST name the unknown environment set

### Requirement: MCP Service Evidence Refreshes Inside Policy Validation

The policy step that validates MCP service evidence MUST refresh required service evidence before
evaluating the evidence contract.

#### Scenario: service evidence check refreshes evidence

- GIVEN the policy graph selects MCP service-evidence validation
- WHEN the service-evidence step executes
- THEN it MUST run the governed service-evidence command with refresh enabled
- AND stale evidence MUST be repaired or reported by that policy step before downstream proof
  families depend on it

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted policy cache covers repo-owned lightweight surfaces

- GIVEN hosted GitHub or GitLab policy lanes run the shared cached policy profile
- WHEN hosted cache paths are declared
- THEN they MUST include repo-owned policy cache roots for docs, quality, and repo policy checks
- AND they MUST include singleton repo-owned policy cache files for CLI metadata, CLI governance,
  module layout, plugin schema, strict audits, BOM, markdownlint, and artifact-path marker checks

#### Scenario: hosted policy cache excludes heavyweight runtime directories

- GIVEN hosted GitHub or GitLab policy cache declarations are rendered
- WHEN cache paths are inspected
- THEN they MUST NOT declare the whole `var/cache` tree
- AND they MUST NOT declare heavyweight or volatile runtime cache directories for mypy, Ruff,
  pytest, Hypothesis, Python bytecode, grimp, import-linter, or changed-scope materialization

#### Scenario: hosted cache paths exist before cache upload

- GIVEN a hosted GitHub or GitLab policy job starts without restored policy cache payloads
- WHEN the job prepares cache state
- THEN it MUST create declared repo-owned policy cache roots with non-hidden sentinel entries
- AND it MUST initialize declared singleton fingerprint cache files with the current cache payload
  version before hosted cache save or upload observes them

#### Scenario: hosted cache finalization re-materializes declared singleton files

- GIVEN a hosted GitHub or GitLab policy job completes its policy commands
- WHEN hosted cache save or upload is about to observe declared policy cache paths
- THEN the job MUST re-run the shared policy cache surface initializer
- AND every declared singleton policy cache file MUST exist even if no policy check updated that
  cache during the job

#### Scenario: hosted policy cache surfaces are observable before policy preflight

- GIVEN a hosted GitHub or GitLab policy job restores policy cache state
- WHEN the job initializes cache surfaces and then starts the cached policy profile
- THEN it MUST emit a concise policy-cache surface summary that reports JSON file count, non-empty
  entry-file count, total cache entries, unreadable JSON count, byte size, stable entry digest, and
  a bounded sample of non-empty cache files
- AND it MUST emit a concise policy-cache fingerprint summary for the canonical agent-directives
  cache entry that reports cached fingerprint, current fingerprint, match status, and reason
- AND it MUST emit those summaries immediately before policy preflight runs
- AND it MUST enable policy preflight cache diagnostics so a warm cache with `cache=0/N` exposes
  whether entries were missing, disabled, stale, or not governed by a preflight policy

#### Scenario: hosted GitLab dependency cache is separate from policy result cache

- GIVEN hosted GitLab jobs restore dependency and policy result caches
- WHEN cache keys and path sets are inspected
- THEN the pip/uv/Node/apt dependency cache MUST use a separate key and path set from repo-owned
  policy result caches
- AND normal hosted GitLab jobs MAY write back the dependency download cache after dependency
  bootstrap
- AND normal hosted GitLab jobs MUST NOT write back repo-owned policy result cache paths

#### Scenario: hosted GitLab policy cache has one writer

- GIVEN hosted GitLab jobs restore dependency and policy result caches
- WHEN cache keys and policy cache resource groups are inspected
- THEN the repo-owned policy result cache key MUST include the GitLab ref slug
- AND non-policy jobs MUST restore the policy result cache without writing it back
- AND the policy job MUST be the only hosted GitLab job that can push updates for that ref-scoped
  policy result cache
- AND hosted GitLab policy jobs MUST serialize cache writeback within one ref
- AND hosted GitLab policy jobs from different refs MUST NOT share one global policy-cache resource
  group

#### Scenario: hosted policy cache fingerprints are checkout-neutral

- GIVEN a hosted policy job restores cache entries created by a prior checkout with identical
  repo-owned inputs
- WHEN policy preflight evaluates cache keys and fingerprints for repo-owned cache surfaces
- THEN persisted cache keys and cache-hit predicates MUST NOT depend on checkout absolute paths or
  fresh checkout mtimes
- AND governed content changes MUST still invalidate the affected cache entry

#### Scenario: hosted policy cache path overrides are repo-root relative

- GIVEN a hosted policy job restores a repo-owned cache file under `var/cache`
- AND the policy step environment provides that cache path as relative path text
- WHEN policy preflight resolves the cache path from the environment
- THEN it MUST resolve the relative cache path against the repository root
- AND standard cache diagnostics for a valid restored payload MUST report `load_reason=ok`

#### Scenario: hosted policy relative cache paths use declared repo root

- GIVEN a hosted policy job declares `DI_EFFECT_REPO_ROOT`
- AND a policy preflight probe resolves a relative cache path from an override or default
- WHEN the caller root is inside the declared repository root and the two roots differ
- THEN the relative cache path MUST resolve against `DI_EFFECT_REPO_ROOT`
- AND cache diagnostics MUST display the path relative to that same declared repository root

### Requirement: Changed-Scope Policy Lanes Share The Cached Fast Profile

Fast and local changed-scope policy lanes MUST invoke policy through one repository-owned cached
fast profile that preserves changed-scope semantics. Hosted policy jobs MUST use the selected cached
policy profile as the single authority for Python/public-private governance checks and MUST NOT run
a duplicate CI-local shell-maintained governance gate after that profile completes.

#### Scenario: hosted fast policy uses the shared cached fast profile

- GIVEN GitHub and GitLab CI templates are synchronized
- WHEN hosted policy jobs render a fast policy invocation
- THEN the command MUST include `--mode fast --profile fast-cached`
- AND generated workflow files MUST match the tracked templates

#### Scenario: local fast CI uses the shared cached fast profile

- GIVEN `di-effect ci pipeline --mode fast` builds its policy stage
- WHEN it materializes the policy command
- THEN the command MUST include `--mode local --profile fast-cached --changed-only`
- AND the stage MUST still run a changed-scope policy lane rather than a full policy substitute

#### Scenario: changed-scope pre-push policy uses the shared cached fast profile

- GIVEN `.githooks/pre-push` plans its changed-scope policy gate
- WHEN it builds the policy command with the governance-facts manifest
- THEN the command MUST include `--mode local --profile fast-cached --changed-only`
- AND the command MUST remain part of the protected publication preflight before remote mutation

#### Scenario: cached fast profile inherits shared policy cache environment

- GIVEN the `fast-cached` policy profile is resolved
- WHEN profile defaults and process environment overrides are materialized
- THEN the profile MUST inherit `policy-cache-enabled`
- AND docs, mypy, ty, CLI, and Mermaid policy defaults MUST remain changed-scope compatible

#### Scenario: cached fast profile keeps ty changed-scope targeted

- GIVEN the `fast-cached` policy profile is resolved with a diff or working-tree changed scope
- WHEN Python quality steps are materialized
- THEN `Check ty` MUST target changed package Python files instead of running a full-scope ty
  command
- AND the ty step MUST be omitted when the changed scope contains no package Python targets

#### Scenario: hosted policy uses profile authority for governance gates

- GIVEN GitHub and GitLab CI templates are synchronized
- WHEN hosted policy jobs render their policy commands
- THEN Python layout, public API, private-symbol, public/private alias, execution-surface, and
  exception-budget governance MUST be selected by the policy profile
- AND the rendered hosted policy job MUST NOT append a second CI-local shell block that invokes
  those governance checks after `di-effect policy run` completes

### Requirement: Documentation Link Probes Emit Distinct Summaries

Documentation proof lanes that run lychee link probes MUST emit probe-specific summaries instead of
leaving operators to distinguish repeated raw lychee compact output.

#### Scenario: fast docs checks distinguish lychee probe summaries

- GIVEN `di-effect docs check fast` runs both lychee link probes
- WHEN the external-link probe completes
- THEN the output MUST include a summary that names the external-link probe
- AND the external-link probe MUST limit checked schemes to `http`, `https`, and `mailto`
- WHEN the local-anchor probe completes
- THEN the output MUST include a summary that names the local-anchor probe
- AND the local-anchor probe MUST limit checked schemes to `file` links and include fragments
- AND the lane MUST preserve lychee diagnostic details when a probe fails
- AND it MUST NOT emit repeated unlabeled lychee compact summaries as the primary success signal

### Requirement: Parallel Proof Steps Emit Flushed Labels

Partitioned proof-lane execution MUST emit labels for secondary parallel steps through the same
flushed default output path used by serial steps.

#### Scenario: secondary labels precede subprocess output

- GIVEN a partitioned proof lane runs primary serial steps and secondary parallel steps
- AND the caller does not provide a custom step emitter
- WHEN a secondary step starts
- THEN the secondary step label MUST be written through the shared default step emitter
- AND the label MUST be flushed before the secondary command can stream subprocess output
- AND serial and parallel phases MUST NOT use different default label emitters

### Requirement: Hosted CI Scheduler Incidents Keep Emulator And Remote Proof Separate

Hosted CI incident handling MUST distinguish repository/job-script proof from provider scheduler and
runner-assignment proof.

#### Scenario: emulator proves job script while remote created pipeline stays unassigned

- GIVEN a hosted GitLab pipeline remains in `created`
- AND its jobs have no runner assignment and no queued-duration measurement
- WHEN the matching local GitLab emulator job succeeds for the same commit and job script
- THEN the emulator result MUST be recorded as repository and job-script proof
- AND it MUST NOT be treated as proof that the remote provider scheduler assigned the original
  pipeline to a runner

#### Scenario: cancel and retry proves stale created pipeline recovery

- GIVEN a stale hosted GitLab pipeline is canceled and retried
- WHEN the retried jobs receive runner assignments and complete successfully
- THEN the incident MAY be classified as a stale provider scheduler state for the original pipeline
- AND the retained evidence MUST include the original stuck status, retry action, runner assignment
  posture after retry, and recovered status
- AND a successfully recovered same-row incident MUST close live opportunity projection while
  preserving the retained evidence for Chronicle-backed analysis

#### Scenario: local emulator proof stays scoped during recovery

- GIVEN local GitLab emulator proof succeeds for a hosted GitLab job script
- WHEN the remote provider pipeline is still in `created` with no runner assignment
- THEN the local proof MUST be used to rule out repository and job-script invalidity for the tested
  lane
- AND remote runner assignment MUST still require remote provider evidence such as runner id, queued
  duration, started timestamp, or a successful retried same-SHA pipeline

### Requirement: Local Prose Gate Duplicates Stay In Quality Gate Triage

Repeated local prose-gate output MUST be classified as quality-gate output aggregation unless a
hosted-only semantic diagnostic drift is proven.

#### Scenario: local Vale duplicate output preserves semantic owner

- GIVEN local policy or docs output repeats the same Vale/prose semantic diagnostic
- AND the diagnostic is reproducible outside hosted CI
- WHEN the agent classifies the failure
- THEN `di-effect-quality-gate-triage` MUST remain the owner
- AND the agent MUST preserve the first semantic diagnostic
- AND the agent MUST identify whether the duplicate emission came from chunked docs checks, strict
  audit aggregation, or Vale executable output before changing tools or prose rules

### Requirement: Evidence Storage Format Selection Is Bounded And Policy-Owned

Skill evidence storage audit MUST derive JSONL size thresholds, bounded tail windows, parser
dependency posture, and projection rules from format-selection policy.

#### Scenario: JSONL audit uses format-selection thresholds

- GIVEN evidence streams exist under the governed runtime artifact roots
- WHEN skill opportunity evidence storage audit evaluates JSONL files
- THEN the large-file threshold, tail sample row limit, and tail sample byte limit MUST come from
  `.config/tooling/repo/format_selection.toml`
- AND known append-only streams with bounded readers MUST remain bounded rather than becoming live
  skill opportunities solely because they grow

#### Scenario: parser dependency upgrades require benchmark evidence

- GIVEN maintainers consider adding or enabling an optional high-performance JSON parser such as
  `orjson`
- WHEN format-selection policy is evaluated
- THEN the policy MUST require representative profiling, parser-bottleneck proof, and preservation
  of canonical helper boundaries before the dependency becomes part of the active parser path

#### Scenario: projections require repeated query evidence

- GIVEN a large JSONL stream is not known to have a bounded reader or projection
- WHEN skill opportunity scan evaluates storage posture
- THEN the stream MUST be reported as an existing skill-portfolio opportunity
- AND the recommended action MUST be a bounded reader, compaction, or projection based on repeated
  random-access, join, or long-window analytics evidence

### Requirement: Convergence Shape Governance Blocks Structural Residue

Policy proof lanes MUST treat convergence-shape as a strict structural residue gate once the live
residual set has been eliminated.

#### Scenario: policy catalog runs strict convergence-shape

- GIVEN current governed package, hook, and example surfaces have no convergence-shape residuals
- WHEN policy step assembly builds the governance convergence-shape step
- THEN the step MUST invoke `di-effect repo check governance convergence-shape --strict`
- AND it MUST NOT rely on a partial no-growth budget for individual legacy residue families

#### Scenario: strict convergence-shape rejects legacy data shells

- GIVEN governed Python code introduces a `NamedTuple` data holder, a bare `pass` residue, copied
  command-surface CLI options, or local shape-normalizer helpers
- WHEN `di-effect repo check governance convergence-shape --strict` evaluates the repository
- THEN the check MUST report the structural residue before closeout
- AND the repair MUST reuse canonical frozen value objects or existing owner helpers rather than
  adding compatibility shells

### Requirement: Pre-Push Full Policy Uses Proof-Preserving Cache Reuse

Pre-push full-policy execution MUST preserve full-policy trigger strength while allowing expensive
strict-audit modes to reuse prior clean cache evidence for unchanged scoped files.

#### Scenario: strict audit modes reuse clean mode cache for changed scoped files

- GIVEN full-policy pre-push runs with strict-audit cache enabled
- AND a previous clean strict-audit mode cache exists for ruff, ruff-advisory,
  ruff-ignored-advisory, markdownlint, mdformat, or Vale
- AND runtime/config state for that mode is unchanged
- AND git can enumerate changed files between the cached HEAD and current HEAD inside that mode's
  governed scope
- WHEN the strict-audit command evaluates the mode
- THEN it MUST rerun that mode only for the changed governed files
- AND it MUST keep the previous clean mode cache as evidence for unchanged governed files
- AND it MUST fall back to the existing full-scope mode execution when the cache, runtime/config
  state, dirty-state, or changed-file proof is absent
- AND the pre-push full-policy stage MUST still record positive `policy_full` timing when full
  policy is triggered

#### Scenario: strict audit owner changes trigger pre-push full policy

- GIVEN a push changes strict-audit execution, cache, or quality-profile owner code
- WHEN pre-push resolves the changed-file scope
- THEN it MUST require the full-policy stage
- AND the hook timing event MUST record positive `policy_full` timing for that push

### Requirement: Git Hooks Guard The Runtime Floor Before Repo Imports

Tracked Git hook entrypoints MUST resolve an import-ready canonical Python 3.12 project runtime
before importing repository hook modules so commit, checkout, merge, rewrite, and push stages fail
closed with an actionable runtime-floor diagnosis instead of crashing on old-interpreter import
errors. When an import-ready canonical project interpreter is available and differs from the current
executable, the entrypoint MUST re-exec under that interpreter even when the current executable
already meets the runtime floor. A normal hook MUST prefer the active or primary project host env
over an arbitrary `DI_EFFECT_PYTHON` override; an external override MAY be selected only when the
bounded child explicitly sets `DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1`. Candidate admission MUST prove
both the Python floor and the hook bootstrap's required import dependencies. Local
branch-publication proof lanes MUST include changed-test coverage for governance-critical githook
entrypoint edits before hosted portability lanes become the first structural test execution.

#### Scenario: old outer Python re-execs into the canonical host env

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` older
  than the repository runtime floor
- AND the active worktree or primary `dev` worktree has an import-ready Python 3.12 host env
- WHEN the hook starts
- THEN the entrypoint MUST resolve that host-env interpreter before importing repo hook modules
- AND it MUST re-exec the same hook under that interpreter
- AND the real hook implementation MUST continue to run from the canonical hook-family package

#### Scenario: missing host env fails with an actionable runtime-floor message

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` older
  than the repository runtime floor
- AND no supported canonical host-env interpreter is discoverable
- WHEN the hook starts
- THEN the entrypoint MUST fail before importing repo hook modules
- AND stderr MUST name the Python 3.12 floor and direct the operator to
  `di-effect env python --ensure`

#### Scenario: governance-critical branch publication runs changed githook tests

- GIVEN a branch publication changes a tracked top-level `.githooks/<hook-name>` entrypoint
- AND the diff triggers the governance-critical full-policy pre-push path
- WHEN the standard branch pre-push plan is assembled
- THEN `policy_full_triggered` MUST run
- AND `changed_tests_fast` MUST also run even when strict mode is not requested
- AND the selected changed tests MUST include the githook entrypoint shape regression before remote
  hosted portability lanes execute

#### Scenario: supported noncanonical Python re-execs into the canonical host env

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` that
  meets the repository runtime floor
- AND the active worktree or primary `dev` worktree has an import-ready canonical Python host env
- AND the canonical executable differs from the outer executable
- WHEN the hook starts
- THEN the entrypoint MUST resolve that host-env interpreter before importing repo hook modules
- AND it MUST re-exec the same hook under that interpreter
- AND the re-exec marker MUST bound the handoff to one transition

#### Scenario: normal hook ignores an unbounded external interpreter override

- GIVEN a normal tracked Git hook has an active or primary import-ready project host env
- AND `DI_EFFECT_PYTHON` names a version-compatible external interpreter
- AND `DI_EFFECT_ALLOW_EXTERNAL_PYTHON` is absent
- WHEN the hook resolves its interpreter before repository imports
- THEN it MUST select the canonical project host-env interpreter
- AND it MUST NOT select the external override merely because its version meets the Python floor

#### Scenario: bounded child explicitly admits an external interpreter override

- GIVEN a bounded child sets `DI_EFFECT_PYTHON` to an import-ready external interpreter
- AND it explicitly sets `DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1`
- WHEN the hook resolver evaluates candidates
- THEN it MAY select that external interpreter
- AND the explicit opt-in MUST remain required for that override path

#### Scenario: candidate missing hook imports is rejected before re-exec

- GIVEN a candidate interpreter meets the Python version floor
- AND it cannot import a dependency required by the hook bootstrap
- WHEN the hook resolver probes the candidate
- THEN it MUST reject the candidate before re-exec
- AND it MUST continue to an import-ready canonical candidate or emit the existing actionable
  runtime-floor diagnosis

### Requirement: Hosted GitLab Mermaid Browser Bootstrap Is Resource-Bounded

Hosted GitLab Mermaid browser bootstrap MUST preserve changed-only proof selection while avoiding
mandatory full desktop Chromium installation when a smaller headless Chromium package can satisfy
Mermaid render checks.

#### Scenario: shallow diff base is recovered before fail-closed browser proof

- GIVEN a hosted GitLab push pipeline has `CI_COMMIT_BEFORE_SHA`
- AND the checkout does not contain that base commit
- WHEN the Mermaid browser bootstrap decides whether Mermaid render is selected
- THEN it MUST attempt a bounded shallow fetch for the missing base
- AND it MUST use the recovered base for changed-path selection when the fetch succeeds
- AND it MUST fall back to fail-closed browser proof only when the base remains unavailable or the
  diff cannot be computed

#### Scenario: headless Chromium shell is preferred for hosted browser proof

- GIVEN hosted Mermaid render proof requires a Chromium-compatible browser
- AND no compatible browser already exists on `PATH`
- WHEN the hosted GitLab bootstrap installs a browser package
- THEN it MUST prefer a headless Chromium shell package before the full Chromium package
- AND the package list MUST remain configurable for runner-specific package availability
- AND package installation MUST use retryable package-manager calls

#### Scenario: unrelated fast diffs skip browser bootstrap

- GIVEN a fast hosted GitLab proof has a usable diff base
- AND changed paths do not touch CI/Mermaid runtime surfaces
- AND changed Markdown files do not contain Mermaid fences
- WHEN the Mermaid browser bootstrap runs
- THEN it MUST skip browser installation
- AND it MUST print that Mermaid render is not selected for the diff

#### Scenario: projection tests assert the script boundary

- GIVEN hosted GitLab docs job projection tests validate runtime ordering
- WHEN Mermaid browser bootstrap is represented by a tracked script
- THEN the tests MUST assert that the runtime check precedes the script invocation
- AND they MUST NOT depend on private inline shell markers from the installer body

#### Scenario: tracked installer scripts are registered by config layout

- GIVEN hosted GitLab Mermaid browser bootstrap is represented by a tracked script under
  `.config/ci/scripts`
- WHEN config-layout policy checks evaluate `.config/ci`
- THEN the script MUST be registered in `.config/tooling/repo/config_layout.toml` as an allowed
  script file
- AND the script MUST be covered by required-file inventory when hosted CI depends on it

### Requirement: Config Layout Proof Is Frontloaded For Config Changes

The repository MUST run config-layout proof before hosted CI becomes the first diagnostic for
tracked `.config/**` layout violations.

#### Scenario: default pre-commit checks config layout

- GIVEN a commit stages tracked files under `.config/`
- WHEN the default fast pre-commit lane selects local hooks
- THEN it MUST run `di-effect repo check config layout`
- AND the hook MUST evaluate the repository-owned config-layout policy rather than a local exception
  list

#### Scenario: changed-scope policy checks config layout

- GIVEN changed-scope policy evaluates a change under `.config/ci/scripts`
- WHEN policy step selection resolves changed flags
- THEN it MUST select `Check config layout`
- AND the step MUST invoke the `repo.check.config.layout` command-plane surface

### Requirement: Markdown Format Preflight Matches Runtime Scope

Markdown format proof lanes MUST compute cache-hit fingerprints from the same Markdown file set that
the underlying formatter command will scan, including implicit governed defaults and scoped target
files.

#### Scenario: include-ssot default scans live OpenSpec specs

- GIVEN `di-effect docs format markdown --check --include-ssot` runs without explicit path arguments
- WHEN the formatter resolves its default Markdown inputs
- THEN it MUST include tracked Markdown under `docs/`
- AND it MUST include live OpenSpec spec Markdown under `openspec/specs/`
- AND it MUST NOT include archived OpenSpec changes by default

#### Scenario: policy preflight expands scoped target files

- GIVEN a policy markdown-format step passes `--targets-file <path>`
- AND the target file contains newline-delimited Markdown paths
- WHEN the policy preflight decides whether the markdown-format cache is a hit
- THEN it MUST fingerprint the expanded target paths
- AND it MUST NOT fingerprint the target-file path as if it were the formatter input

### Requirement: Hosted Python Dependency Installs Use Bounded Uv HTTP Timeouts

Hosted and emulator Python dependency install lanes MUST route uv installs through the shared
repository installer with a bounded HTTP timeout that is overridable by runner environment.

#### Scenario: shared Python installer exports bounded uv timeout

- GIVEN a hosted or emulator CI lane installs Python dependencies through
  `.config/ci/scripts/install_python_dependencies.sh`
- WHEN the helper invokes `uv pip install`
- THEN the helper MUST export `UV_HTTP_TIMEOUT` before invoking uv
- AND the default timeout MUST be longer than uv's short request default
- AND a runner-provided `UV_HTTP_TIMEOUT` or repository `DI_EFFECT_CI_UV_HTTP_TIMEOUT` value MUST
  remain able to override the default.

### Requirement: CI External Downloads Preserve Retryable Partial Payloads

CI external download helpers MUST use one shared repository helper with a bounded attempt budget,
resumable partial payloads, low-speed protection, temp-file staging, and non-empty output validation
before downstream extraction or transform steps consume the payload.

#### Scenario: shared download helper resumes partial payloads

- GIVEN a hosted or emulator CI helper invokes `.config/ci/scripts/download_file.sh`
- AND a previous attempt left a non-empty temporary payload for the same destination
- WHEN the next attempt starts
- THEN the helper MUST attempt to resume the partial payload before restarting the download from
  zero
- AND servers that reject resume MUST fall back to a fresh download attempt
- AND only a successful non-empty payload may replace the destination path

#### Scenario: shared download helper bounds slow external transfers

- GIVEN a hosted or emulator CI helper invokes `.config/ci/scripts/download_file.sh`
- WHEN the helper calls curl
- THEN it MUST apply connection timeout, total timeout, low-speed limit, and low-speed duration
  controls derived from repository-owned environment defaults
- AND the controls MUST remain overridable by CI runner environment variables

### Requirement: Proof Catalog Helpers Reject Stale Mypy Suppressions

Proof-owned example catalog helpers MUST remove stale mypy suppressions when the typed call surface
no longer produces the suppressed finding.

#### Scenario: stale example catalog suppression is removed

- GIVEN the broad fast-cached policy lane runs mypy across proof-owned example catalog helpers
- WHEN mypy reports an unused `type: ignore` suppression in an example catalog helper
- THEN the stale suppression MUST be removed
- AND the helper call MUST continue to pass the canonical mypy lane without adding an alias wrapper
  or broadening the helper contract

### Requirement: Broad Ty Findings Are Resolved At Dynamic Boundaries

Broad `ty` proof-lane findings in proof-owned command and runtime helpers MUST be resolved at the
local dynamic boundary with explicit typed adapters or runner contracts.

#### Scenario: dynamic payload access stays typed

- GIVEN a proof-owned runtime helper consumes ledger, registry, or report payloads loaded from
  dynamic data
- WHEN the broad `ty` lane flags keyed access through an ambiguous dynamic mapping
- THEN the helper MUST normalize the payload into a typed local record shape before keyed access
- AND it MUST preserve the existing validation semantics

#### Scenario: command helper runners follow the helper contract

- GIVEN a command helper accepts a runner contract over `object`
- WHEN a proof-owned command registers a local runner with that helper
- THEN the local runner MUST accept the helper contract and normalize any required runtime fields
  locally
- AND it MUST NOT narrow the callable parameter type in a way that fails the broad `ty` lane

### Requirement: Proof Lane Specifications Stay Formatter-Stable

Proof-lane execution specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes proof-lane spec structure

- GIVEN a live `proof-lane-execution` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected proof-lane specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `proof-lane-execution` OpenSpec
  delta before local closeout

### Requirement: Governance Policy Runtime Uses Core Effect Capabilities

Governance policy runtime surfaces MUST use the core DI-Effect substrate for new policy programs:
core `Effect` for execution, core `PolicyContext` for policy input, injected core `Clock` for time,
injected core `EventBus` for event publication, and injected evidence capability for evidence
publication.

#### Scenario: governance policy program publishes event and evidence through injected capabilities

- GIVEN a governance policy effect program has a `PolicyContext`, policy rules, a core clock, a core
  event bus, and an evidence sink
- WHEN the program runs
- THEN policy rules MUST evaluate through the core policy engine
- AND the event timestamp MUST come from the injected clock
- AND the event MUST publish through the injected event bus
- AND evidence MUST record through the injected evidence sink

#### Scenario: event publication failure stays in core Result

- GIVEN the injected event bus rejects a governance policy event
- WHEN the governance policy effect program runs
- THEN the program MUST return a core `Result.failure`
- AND it MUST NOT record evidence after the event publication failure

#### Scenario: evidence publication failure stays in core Result

- GIVEN policy evaluation and event publication succeed
- AND the injected evidence sink rejects the evidence payload
- WHEN the governance policy effect program runs
- THEN the program MUST return a core `Result.failure`
- AND the failure MUST preserve the evidence sink error

#### Scenario: substrate is additive

- GIVEN existing policy checks still use their current command and rendering paths
- WHEN the governance core-effect substrate is introduced
- THEN existing command semantics MUST remain unchanged
- AND future policy migrations MAY adopt the substrate one check at a time

### Requirement: Tooling Core Effect Substrate Is Registered As Core-Authority Evidence

Runtime-heavy proof-lane policy substrates MUST be declared in tooling core-authority policy when
they are discovered under governed runtime roots.

#### Scenario: core-backed effect substrate is converged authority evidence

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/effect_substrate`
  imports core computation, planning, and event families directly
- WHEN tooling core-authority governance scans runtime-heavy policy lanes
- THEN `.config/tooling/repo/tooling_core_authority.toml` MUST declare the effect-substrate lane
  explicitly
- AND the lane MAY be marked converged only while it continues to import the required core families
  directly

### Requirement: Push Proof-Lane Tests Remain Fixture-Current And Environment-Isolated

Push proof-lane tests that validate generated contract fixtures or scoped CLI target handling MUST
remain deterministic under the same environment used by pre-push hooks.

#### Scenario: module dependency contract fixtures include declared dependency edges

- GIVEN a module dependency contract permits a repository-local dependency edge
- WHEN the default contract fixture test asserts allowed dependency targets
- THEN the fixture MUST include that declared target
- AND the test MUST fail when the generated contract projection and expected fixture diverge

#### Scenario: scoped-target entrypoint tests avoid shared push cache state

- GIVEN a CLI entrypoint test asserts explicitly parsed positional paths
- AND the entrypoint also accepts a `--targets-file` option
- WHEN the test runs under a pre-push environment that may have populated shared scoped-target cache
  files
- THEN the test MUST use isolated targets-file state for parser assertions
- AND runtime tests MAY cover merge semantics separately with controlled targets-file contents

### Requirement: CLI Proof Tests Isolate Ambient Hosted CI Output Defaults

CLI proof-lane tests that assert non-CI command shapes MUST isolate ambient hosted CI variables when
the command implementation also supports CI-specific default output behavior.

#### Scenario: Ruff non-CI command-shape tests ignore ambient GitLab CI

- GIVEN Ruff command generation defaults to GitLab output when `GITLAB_CI` is enabled
- AND a unit test asserts the non-CI `ruff check` command shape
- WHEN the test runs inside hosted GitLab CI
- THEN the test MUST clear the ambient CI output-format environment before invoking the command
- AND a separate focused test MUST cover the explicit GitLab default-output behavior

### Requirement: Structured Test Fixture Writes Use Canonical Boundary Helpers

Proof-lane tests that write JSON or TOML fixture files MUST use the canonical test helper for that
format instead of direct `Path.write_text(...)` serialization.

#### Scenario: JSON and TOML test fixtures avoid direct text-boundary writes

- GIVEN a test needs to materialize a JSON or TOML fixture file
- WHEN the fixture content is written to disk
- THEN JSON fixtures MUST use `tests._json` writer helpers
- AND TOML fixtures MUST use `tests._toml` writer helpers or canonical stdlib TOML writers
- AND direct `Path.write_text(...)` writes MUST NOT be used for JSON or TOML fixture serialization

### Requirement: DocOS Subject Proof Helpers Narrow Generated Payload Boundaries

DocOS subject-closure proof helpers MUST narrow generated JSON/TOML payload mappings before typed
proof gates consume those mappings.

#### Scenario: subject closure projection satisfies typed proof gates

- GIVEN DocOS subject-closure helpers load generated manifest or fact-ledger payloads
- WHEN they validate that a payload row is mapping-shaped
- THEN they MUST project the row through a concrete typed mapping before `.get(...)` access
- AND optional mapping lookups MUST be held in optional locals until their presence is checked
- AND MCP subject response builders MUST not call mapping methods on values still typed as `object`

### Requirement: Typer Main Bindings Remain Canonical For Proof-Owned CLIs

Proof-owned Typer CLI modules MUST bind their public `main` entrypoint through the canonical
entrypoint helper without local wrapper signatures unless the module adds behavior that the helper
does not provide.

#### Scenario: direct Typer app main binding preserves typed argv handling

- GIVEN a proof-owned Typer CLI module exposes a module-level `main`
- AND the module does not need custom entrypoint behavior beyond optional `argv` projection
- WHEN the module binds the entrypoint
- THEN it MUST use the canonical `typer_app_main(app)` callable directly
- AND it MUST NOT wrap the helper with unsupported keyword arguments
- AND broad `ty` validation MUST see an integer-returning entrypoint callable

### Requirement: Strict Ruff Advisory Convergence Shape Avoids Private Passthrough Helpers

Strict Ruff advisory proof execution MUST call canonical token and rule resolver functions directly
when no additional policy, validation, or payload behavior is needed.

#### Scenario: strict Ruff advisory summary uses canonical resolvers directly

- GIVEN strict Ruff advisory execution needs report, summary, and rule resolver values
- WHEN convergence-shape governance evaluates the changed strict Ruff advisory implementation
- THEN the implementation MUST call the canonical Ruff advisory resolver functions directly
- AND local private helper functions MUST NOT be retained when they only forward the same arguments
  to those canonical functions

### Requirement: Strict Vale Pre-commit Runs One Canonical Scope Invocation

The strict Vale pre-commit hook MUST run through one canonical strict-audit invocation and MUST NOT
accept pre-commit filename batches.

#### Scenario: pre-commit Markdown lanes delegate batching to strict-audits

- GIVEN `.pre-commit-config.yaml` and `.pre-commit-fast.yaml` define `strict-vale-changed`
- WHEN either pre-commit lane runs with many Markdown files
- THEN each hook MUST set `pass_filenames: false`
- AND each hook MUST set `require_serial: true`
- AND each hook MUST continue invoking
  `di-effect repo check quality strict-audits --mode vale --no-cache`
- AND strict-audits MUST own Vale scope selection instead of pre-commit xargs file batches

### Requirement: Offline Pre-Commit Cache Admission

The local CI pipeline MUST provide an opt-in offline mode that reads `.pre-commit-config.yaml`,
verifies each required remote pre-commit repository revision and dependency-specific cache entry
from the local pre-commit store without creating or updating that store, and blocks hook execution
when any required entry is absent.

#### Scenario: offline cache is incomplete

- GIVEN an operator runs `di-effect ci pipeline --offline`
- AND one remote repository or dependency-specific cache entry declared by `.pre-commit-config.yaml`
  is absent from the local pre-commit store
- WHEN the pipeline performs offline admission
- THEN it MUST emit a structured result with state `offline_precommit_cache_missing`
- AND it MUST return a nonzero result before selected hook stages execute
- AND it MUST identify the missing repository, revision, and additional dependencies

#### Scenario: offline cache is complete

- GIVEN an operator runs `di-effect ci pipeline --offline`
- AND every remote repository and dependency-specific cache entry declared by
  `.pre-commit-config.yaml` exists locally
- WHEN the pipeline performs offline admission
- THEN it MUST continue to the configured local CI stages
- AND child Git commands MUST be restricted to the file protocol
- AND the default pipeline invocation without `--offline` MUST retain its existing behavior

[config-control-plane-interactive-profile]: ../../../.config/tooling/control_plane/profiles/interactive.toml
[implementation-changed-tests-runtime]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/changed/runtime.py
[implementation-collaboration-hardening]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/collaboration_hardening.py
[implementation-config-layout]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py
[implementation-control-plane-lock]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/control_plane_lock.py
[implementation-doc-quality-command]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[implementation-handoff-recovery]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/runtime/handoff_recovery.py
[implementation-import-boundary-scanning]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/imports/scanning.py
[implementation-integration-suite]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/integration/runtime/suite.py
[implementation-mcp-render-contract]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/render_contract.py
[implementation-portability-inspection-hints]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/imports/inspection.py
[implementation-portability-inspection-startup]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/imports/inspection.py
[implementation-section-governance]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py
[proof-changed-command-kernel]: ../../../tests/unit/di_effect_tooling/tests/changed/entrypoints/test_command_kernel.py
[proof-integration-suite]: ../../../tests/unit/di_effect_tooling/repo/integration/runtime/test_suite.py
[proof-opportunity-command]: ../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[proof-unit-tests-root]: ../../../tests/unit/di_effect_tooling/
