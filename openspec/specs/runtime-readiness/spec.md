# Runtime Readiness Specification

---

## Purpose

Runtime readiness, Docker-first assumptions, and doctor or probe controls.

---

## Requirements

### Requirement: Docker-First Runtime

All agent tools and services MUST be runnable via Docker Compose without requiring local
installation of tool-specific runtimes.

#### Scenario: Agentic toolchain startup

- GIVEN a clean Docker environment
- WHEN `docker compose -f tools/agentic/docker-compose.agentic-tools.yml up` runs using
  \[`tools/agentic/docker-compose.agentic-tools.yml`\][config-agentic-docker-compose]
- THEN all defined services start successfully

#### Scenario: Temporal compose image policy follows the tracked UI image

- GIVEN `tools/autonomy/docker-compose.temporal.yml` declares the Temporal UI image
- WHEN `di-effect repo check runtime temporal governance` validates the Temporal runtime image
  policy
- THEN the required Temporal UI image token MUST match the tracked Compose UI image
- AND a stale prior Temporal UI image token MUST fail the governance check instead of blocking the
  current Compose runtime

### Requirement: Canonical Host Env Readiness Requires Import-Ready Locked Requirements

Canonical host-env readiness surfaces MUST treat the pixi interpreter and the locked dev
requirements as one readiness boundary for repo command-plane startup.

#### Scenario: env python ensure repairs locked requirements before printing the interpreter

- GIVEN `.pixi/envs/di-effect` exists but does not contain the packages required by the tracked dev
  lock
- WHEN an operator runs `di-effect env python --ensure`
- THEN the command MUST synchronize the locked dev requirements into the canonical pixi env
- AND it MUST update the host-env requirements proof for the current lock and interpreter
- AND it MUST print the canonical interpreter path only after the env is command-plane ready

#### Scenario: root command does not fall back to system Python for a broken pixi env

- GIVEN no explicit `DI_EFFECT_PYTHON` override is set
- AND the canonical pixi host env exists but cannot import the command-plane entrypoint
- WHEN an operator invokes the root `di-effect` command
- THEN the wrapper MUST repair the canonical pixi env from the tracked dev requirements lock
- AND it MUST retry the command-plane entrypoint import under that pixi interpreter
- AND it MUST fail with a clear canonical host-env error if the env remains not import-ready
- AND it MUST NOT silently execute repo command-plane code under system `python3`

#### Scenario: dev-toolchain pydoclint probe prepares overlapping parser distributions before import

- GIVEN the locked dev requirements install both `docstring-parser` and `docstring-parser-fork`
- AND those distributions may materialize a mixed top-level `docstring_parser` package depending on
  installer order
- AND package initialization may import a fork-style parser module before `docstring_parser.common`
  has been patched
- WHEN `di-effect repo check runtime dev-toolchain` evaluates pydoclint command-plane compatibility
- THEN the repo-owned docstring-parser compatibility adapter MUST prepare the active
  `docstring_parser.common` module before importing pydoclint modules
- AND the prepared module MUST expose the fork parser symbols needed by pydoclint, including
  `ATTR_KEYWORDS`, `DocstringAttr`, and `DocstringYields`
- AND fork-style yield metadata construction with `yield_name` MUST be accepted
- AND existing fork-style `DocstringYields` metadata that is not a `DocstringReturns` subclass MUST
  remain visible through normalized `many_yields`
- AND the dev-toolchain check MUST report the interpreter ready when the locked requirements are
  otherwise installed and import-ready

#### Scenario: hosted non-portability jobs inherit the authority Python image

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares runtime default Python
  3.12
- AND a hosted GitLab or GitHub CI job is not an explicit Python portability matrix job
- WHEN CI template policy tests evaluate hosted job runtime setup
- THEN GitLab default jobs MUST inherit the authority default Python container image
- AND the hosted GitLab default image MAY use the non-slim authority default image when bootstrap
  tool availability is part of the proof-lane contract
- AND GitHub non-matrix jobs that set up Python MUST use the authority default Python version
- AND only explicit portability matrix jobs MAY use the authority-declared portability lanes

### Requirement: Temporal Runtime Doctor Poller Readiness Controls

Temporal runtime doctor MUST allow callers to set Temporal address and task-queue probe inputs
together with minimum workflow and activity poller thresholds before reporting readiness.

#### Scenario: Explicit task-queue threshold is enforced

- GIVEN a runtime doctor invocation with an explicit Temporal address, task queue, and minimum
  poller thresholds
- WHEN observed workflow or activity poller counts fall below those thresholds
- THEN the doctor path MUST report the runtime as not ready
- AND the failure output MUST identify the threshold-driven poller shortfall

#### Scenario: Default invocation preserves current behavior

- GIVEN a runtime doctor invocation that does not pass the new probe controls
- WHEN the doctor path runs against a healthy deployment
- THEN readiness MUST continue to use the default probe behavior
- AND existing callers remain backward-compatible

#### Scenario: Temporal compose image policy follows governed runtime versions

- GIVEN `tools/autonomy/docker-compose.temporal.yml` declares the governed Temporal runtime images
- WHEN the Temporal runtime governance check validates required compose images
- THEN its required image policy MUST match the compose surface versions for the Temporal server,
  admin tools, and UI services
- AND a compose image version refresh MUST update the governance policy in the same closeout scope

### Requirement: Canonical Runtime Readiness Helpers Are Shared Across Host And Container Flows

Docker autonomy runtime readiness and GitLab validation backend readiness MUST reuse shared
package-owned runtime helpers so host and container entrypoints observe the same readiness contract.

#### Scenario: Docker autonomy runtime actions share one readiness surface

- GIVEN `di_effect_tooling.repo.temporal_runtime.__main__` runs a status, doctor, start, stop, or
  recover action
- WHEN it evaluates Docker runtime state
- THEN it MUST delegate to shared package-owned Docker runtime helpers
- AND readiness, service-status, and CI-toolchain probe semantics MUST come from those canonical
  helpers rather than script-local copies

#### Scenario: GitLab validation entrypoints share backend readiness checks

- GIVEN GitLab validation or CI emulation entrypoints need backend availability or command
  resolution
- WHEN they evaluate `glab` or `gitlab-ci-local` readiness
- THEN they MUST reuse the canonical package-owned GitLab validation runtime helpers
- AND host and container entrypoints MUST keep one backend-selection contract

### Requirement: MCP Smoke Readiness Binds Evidence To The Active Checkout Root

MCP smoke and readiness evidence surfaces MUST bind their repo-owned runtime directories to the
active checkout root when they run inside a recognizable checkout, even when a loaded installed or
user-level MCP config still encodes another checkout root.

#### Scenario: current checkout root wins over config-inferred root during smoke

- GIVEN an operator runs `di-effect workspace mcp smoke` from an isolated worktree or other
  recognizable checkout
- AND a loaded MCP config can still infer another checkout root from `cwd` or `--root` args
- WHEN smoke resolves its repo root and runtime output locations
- THEN the explicit `--repo-root` value, when provided, MUST win first
- AND otherwise the current checkout root MUST win over config-inferred roots
- AND smoke evidence under `var/tools/mcp/` MUST be written under that active checkout root

#### Scenario: config-inferred root remains available outside a recognizable checkout

- GIVEN an operator runs MCP smoke outside a recognizable repository checkout
- AND the loaded MCP config can infer one repository root from `cwd` or `--root` args
- WHEN smoke resolves its repo root
- THEN it MAY use the config-inferred root
- AND that fallback MUST preserve existing non-checkout behavior

### Requirement: Compatibility Work-Tracking Provider Runtime Manager Owns Doctor And Recovery Convergence

Compatibility work-tracking provider status CLI surfaces MUST load the tracked work-tracking env
overlay by default so readiness, control-plane lock evaluation, and runtime probes observe one
merged repository-local environment contract.

#### Scenario: provider status CLI loads tracked env overlay for the compatibility provider

- GIVEN an operator runs `di-effect repo check runtime work-tracking provider-status` from a
  repository checkout
- AND `.config/env/tools/.env.tools.local` MAY contain compatibility-provider runtime values
- WHEN the provider status CLI evaluates readiness or runtime probes
- THEN it MUST load the tracked work-tracking env overlay unless `--no-env-file` is set
- AND control-plane lock evaluation, provider summaries, and runtime probes MUST use that merged
  environment consistently

#### Scenario: local compatibility-provider runtime values are canonicalized before readiness checks

- GIVEN the tracked local compatibility-provider env specifies the canonical local port
- AND a stale local alias still points the MCP URL at an obsolete loopback endpoint
- AND the MCP auth header alias is empty or placeholder-shaped while the token is present
- WHEN repo-local work-tracking readiness helpers normalize the compatibility-provider env contract
- THEN they MUST canonicalize the local base URL and MCP URL to the tracked loopback endpoint
- AND they MUST derive the MCP auth header from the token when needed
- AND provider status, runtime env overlays, and runtime probes MUST observe the same canonicalized
  values

### Requirement: Compatibility-Provider Smoke Diagnostics Explain Local HTTP Bridge Rejections

MCP smoke diagnostics MUST translate `mcp-remote` non-HTTPS rejections for compatibility-provider
endpoints into an actionable repo-local readiness hint instead of leaving operators with raw stderr
only.

#### Scenario: compatibility-provider smoke explains trusted local HTTP bridge rejection

- GIVEN `di-effect workspace mcp smoke` captures stderr for one compatibility-provider server
- AND stderr contains the `mcp-remote` message that non-HTTPS URLs are only allowed for localhost or
  when `--allow-http` is provided
- WHEN the smoke diagnostic layer renders the human-facing failure hint
- THEN the hint MUST explain that the endpoint is a non-local plain HTTP endpoint
- AND it MUST mention `--allow-http` for trusted local Docker hostnames such as
  `host.docker.internal`
- AND it MUST direct the operator to switch the tracked MCP URL alias to `https://` or `localhost`
  when `--allow-http` is not intended
- AND it MUST point the operator to the captured stderr log path

### Requirement: Compatibility-Provider Runtime Readiness Uses One Canonical Env Resolver

Local compatibility-provider runtime readiness, env overlay loading, and proof scripts MUST resolve
canonical base URL, MCP URL, auth header, and runtime endpoint details through one shared typed
compatibility-provider env resolver.

#### Scenario: local loopback drift normalizes to the tracked canonical port

- GIVEN local compatibility-provider env inputs specify the tracked canonical port
- AND one local base URL or MCP URL still points at an obsolete alternate loopback port
- WHEN the shared compatibility-provider env resolver normalizes the env payload
- THEN it MUST treat the tracked local port as canonical
- AND it MUST return canonical local base and MCP URLs rooted at that port

#### Scenario: runtime probes consume typed compatibility-provider runtime details

- GIVEN a runtime probe, bootstrap path, or proof script needs the effective local
  compatibility-provider endpoint
- WHEN it resolves compatibility-provider runtime details
- THEN it MUST consume the shared typed compatibility-provider env config
- AND it MUST NOT reconstruct the endpoint contract through a separate script-local parser

#### Scenario: env overlay resolution does not preserve retired MCP-derived fallback

- GIVEN work-tracking provider readiness, projection, reconciliation, control-plane lock, or
  problem-triggered acceptance loads provider environment values
- WHEN the work-tracking env overlay resolver builds the effective environment
- THEN only process environment values and the selected env-file overlay MUST contribute provider
  values
- AND command surfaces, profile defaults, report inputs, and env helpers MUST NOT preserve the
  retired MCP auth-token fallback control
- AND env helpers MUST NOT return retired fallback metadata fields

### Requirement: Canonical Local Runtime Services Stay Docker-Owned

Repo-owned canonical local runtime services MUST remain Docker-first, including PostgreSQL when it
belongs to the governed local stack.

#### Scenario: governed local runtime stack keeps database ownership inside Docker

- GIVEN a canonical local runtime stack includes PostgreSQL as part of its governed services
- WHEN maintainers publish or validate that stack
- THEN the PostgreSQL service MUST be expressed as a Docker-managed service
- AND persistent state MUST be owned through the governed runtime layout rather than host-native ad
  hoc setup

#### Scenario: host-native scratch services do not redefine readiness policy

- GIVEN an operator runs a personal host-native database outside the governed runtime stack
- WHEN runtime-readiness policy evaluates canonical repository readiness
- THEN that host-native service MAY remain a personal compatibility convenience
- BUT it MUST NOT redefine the canonical repository runtime contract

### Requirement: Canonical Repo Runtime Readiness Is Temporal-First

Canonical repo-system runtime readiness MUST evaluate the governed Temporal execution stack and MUST
not require optional external orchestrator stacks that belong to capability-specific validation.

#### Scenario: default runtime doctor checks the Temporal execution stack only

- GIVEN an operator runs the canonical unattended runtime readiness flow
- WHEN readiness is evaluated for the repo-system rail
- THEN Temporal services, worker liveness, and schedule health MUST be part of the readiness
  contract
- AND Airflow, Dagster, Prefect, and DolphinScheduler MUST NOT be required for that default kernel
  readiness result

#### Scenario: capability-specific scheduler validation stays optional

- GIVEN a targeted proof lane validates one Airflow, Dagster, Prefect, or DolphinScheduler surface
- WHEN that validation runs
- THEN it MAY fail or pass independently as capability-specific evidence
- BUT the absence of those optional stacks MUST NOT redefine canonical repo-kernel runtime
  unreadiness

### Requirement: Hosted CI Bootstrap Uses Explicit Repository Wrapper And Python Contracts

Hosted CI and local CI emulation MUST resolve the repository `di-effect` wrapper and Python runtime
contracts through repo-owned CI helpers before invoking repository gates.

#### Scenario: clean hosted GitLab container resolves the wrapper

- GIVEN a GitLab CI job starts from a clean Python container image
- WHEN the job runs a repository gate through `di-effect`
- THEN the job MUST have a repository-local `di-effect` command on `PATH`
- AND `DI_EFFECT_REPO_ROOT` MUST point at the checked-out project directory
- AND `DI_EFFECT_PYTHON` MUST intentionally resolve to the container Python interpreter

#### Scenario: local host override cannot silently use system Python

- GIVEN an operator runs the root `di-effect` wrapper outside hosted CI
- AND `DI_EFFECT_PYTHON` is set to a system interpreter such as `python3`
- WHEN the wrapper evaluates the runtime
- THEN it MUST fail with a clear canonical pixi host-env message
- AND it MUST NOT execute repository command-plane code under that system interpreter

#### Scenario: GitLab local fast scope remains host-authored

- GIVEN `di-effect ci gitlab-local` starts a fast local GitLab emulation run
- AND the copied container workspace creates a synthetic baseline commit
- WHEN fast policy and changed-test stages resolve changed scope
- THEN they MUST consume the host materialized governance-facts manifest explicitly
- AND they MUST NOT replace that manifest with an empty container working-tree diff

#### Scenario: MCP-sensitive GitLab local scope prepares evidence before policy

- GIVEN `di-effect ci gitlab-local` starts a fast local GitLab emulation run
- AND the host-authored governance-facts manifest includes MCP-sensitive changed paths
- WHEN the local GitLab job reaches its pre-policy bootstrap
- THEN it MUST run repo-local MCP smoke before `di-effect ci pipeline --mode fast`
- AND the policy stage MUST see fresh MCP service evidence from the emulated container workspace

#### Scenario: MCP-sensitive GitHub act local scope prepares evidence before policy

- GIVEN `di-effect ci act --job ci-fast` starts a local GitHub Actions fast emulation run
- AND the host-authored governance-facts manifest includes MCP-sensitive changed paths
- WHEN the local workflow reaches its pre-policy bootstrap
- THEN it MUST run repo-local MCP smoke before `di-effect ci pipeline --mode fast`
- AND the policy stage MUST see fresh MCP service evidence from the emulated copied workspace

#### Scenario: GitLab local refuses untracked working-tree inputs

- GIVEN `di-effect ci gitlab-local` starts a non-dry-run local GitLab emulation run
- AND the working tree contains untracked files
- WHEN the local emulator wrapper performs preflight
- THEN it MUST fail before starting the container job
- AND it MUST explain that gitlab-ci-local container materialization excludes untracked files

#### Scenario: local emulator runtime artifacts stay out of changed scope

- GIVEN local CI emulator runs have produced runtime artifacts under `.gitlab-ci-local/`
- WHEN GitLab local or GitHub `act` materializes host-authored changed-scope facts
- THEN those emulator runtime artifacts MUST NOT enter the governed changed-scope manifest
- AND policy gates MUST evaluate the authored repository changes instead of emulator residue

#### Scenario: GitHub act local fast emulation bootstraps copied workspaces

- GIVEN `di-effect ci act --job ci-fast` starts a local GitHub Actions fast emulation run
- AND `act` materializes a copied workspace that may not contain a usable git checkout
- WHEN the local workflow reaches repository policy, pre-commit, or test gates
- THEN the workflow MUST expose the repository `di-effect` command through `GITHUB_PATH`
- AND it MUST bind `DI_EFFECT_PYTHON=python` to the setup-python interpreter explicitly
- AND it MUST install the locked dev dependency set before invoking the repository command plane
- AND it MUST write host-materialized governance facts into the copied workspace
- AND it MUST initialize a synthetic git baseline when the copied workspace is not a git worktree
- AND fast policy and changed-test stages MUST consume the host-authored governance-facts manifest
  instead of an empty copied-workspace diff

#### Scenario: Docker CI gate resolves container-owned Python and formatter tools

- GIVEN the autonomy Docker `gate-ci` service starts from the repository gate image
- WHEN the service healthcheck or CI pipeline invokes `di-effect`
- THEN `DI_EFFECT_REPO_ROOT` MUST point at `/workspace`
- AND `DI_EFFECT_PYTHON` MUST resolve to the container Python interpreter
- AND the wrapper MUST accept that interpreter only because the Docker gate contract is active
- AND `taplo` and `shfmt` MUST be available in the gate image before pre-commit runs

#### Scenario: Docker CI gate projects linked worktree Git metadata

- GIVEN `/workspace` is a linked task worktree mounted into the autonomy Docker `gate-ci` service
- AND `/workspace/.git` points at a host gitdir unavailable at that absolute path inside the
  container
- WHEN the autonomy container bootstrap starts a CI child process
- THEN it MUST project the host worktree parent through the mounted host-worktree mirror so native
  Git discovery can resolve the `.git` file
- AND it MUST NOT rewrite the worktree `.git` file
- AND it MUST NOT leak global `GIT_DIR`, `GIT_WORK_TREE`, or `GIT_COMMON_DIR` into nested test
  repositories when path projection succeeds

#### Scenario: CI test workers are bounded explicitly

- GIVEN a Docker gate or hosted CI job runs `di-effect test run`
- WHEN the suite would otherwise inherit pyproject `-n auto`
- THEN CI configuration MUST set `DI_EFFECT_TEST_WORKERS` to an explicit bounded integer
- AND the test runner MUST use that value as the xdist worker count

#### Scenario: Local full CI matches hosted coverage-fail posture

- GIVEN hosted GitHub and GitLab test jobs generate coverage artifacts with
  `di-effect test run --no-cov-fail`
- WHEN local Docker gate runs `di-effect ci pipeline --mode full`
- THEN the full test stage MUST also pass `--no-cov-fail`
- AND coverage reports MUST still be generated for downstream coverage lanes
- AND repository-wide coverage fail-under MUST NOT be enforced by the general full-CI test stage

#### Scenario: non-portability CI jobs use the root default Python

- GIVEN a hosted or emulated CI job is not an explicit Python portability matrix job
- WHEN the job completes repository bootstrap or installs a secondary runtime such as Node
- THEN `python` MUST resolve to `tool.di_effect.python.default`
- AND `DI_EFFECT_PYTHON` MUST resolve to the same Python minor version
- AND an operating-system package manager installing `python3` or `python3.x` MUST NOT change the
  repository command-plane interpreter

#### Scenario: portability CI jobs use their matrix Python

- GIVEN a hosted or emulated CI job is an explicit Python portability matrix job
- AND the job declares `PYTHON_VERSION`
- WHEN the job completes repository bootstrap
- THEN `python` MUST resolve to `PYTHON_VERSION`
- AND `DI_EFFECT_PYTHON` MUST resolve to the same Python minor version

#### Scenario: precommit shellcheck uses repository-installed runtime

- GIVEN a hosted CI precommit job needs to run the ShellCheck hook
- WHEN the job bootstraps pre-commit tooling
- THEN ShellCheck MUST be installed through repository-owned CI bootstrap before the hook runs
- AND the ShellCheck pre-commit hook MUST execute the installed system `shellcheck` binary
- AND pre-commit MUST NOT build a `shellcheck_py` hook environment that downloads ShellCheck during
  hook installation

#### Scenario: optional pydantic smoke retries isolated pip installs

- GIVEN a hosted CI optional pydantic smoke job installs an optional lockfile into its isolated venv
- WHEN a pip install command fails because a package download is interrupted
- THEN the smoke script MUST retry the same pip install command within a bounded attempt budget
- AND the retry MUST apply before `pip check` and the optional pydantic focused tests run
- AND the script MUST preserve the isolated venv and lockfile authority

#### Scenario: CI bootstrap surfaces use role-based config paths

- GIVEN `.config/ci` contains hosted templates, local emulator configs, shell helpers, and policy
  data
- WHEN hosted CI templates or local emulator defaults resolve those surfaces
- THEN executable shell helpers MUST live under `.config/ci/scripts/`
- AND hosted CI source templates MUST live under `.config/ci/templates/hosted/`
- AND local emulator configs MUST live under `.config/ci/emulators/`
- AND static CI policy data MUST live under `.config/ci/policies/`

#### Scenario: shared dependency bootstrap retries interrupted downloads

- GIVEN a hosted or emulated CI job installs repository Python dependencies
- WHEN pip or uv dependency download fails because the network stream is interrupted or times out
- THEN the install command MUST be retried by the repo-owned Python dependency installer within a
  bounded attempt budget
- AND the retry MUST apply before docs, policy, tests, or runtime dev-toolchain gates run
- AND non-portability jobs MUST still validate the root default Python runtime before repository
  gates run

### Requirement: Dev Toolchain Readiness Is Interpreter-Aware

The dev-toolchain readiness check MUST evaluate required modules and formatter probes according to
the active interpreter's version-compatible requirements profile instead of applying one modern
host-tool set to every supported Python version.

#### Scenario: legacy interpreter omits modern-only modules

- GIVEN the active interpreter is older than the Python marker for a dev tool in
  `requirements-dev.txt`
- WHEN `di-effect repo check runtime dev-toolchain` collects required modules
- THEN the check MUST omit that module from the missing-module list
- AND the command MUST continue to validate modules that are compatible with the active interpreter

#### Scenario: modern interpreter remains strict

- GIVEN the active interpreter satisfies the Python markers for modern dev tools
- WHEN `di-effect repo check runtime dev-toolchain` runs
- THEN the check MUST require those modern modules
- AND it MUST keep formatter runtime probes enabled for interpreters that install mdformat

### Requirement: Host Env Requirements Installs Filter Inapplicable Marker Rows

Repo-owned pip requirement installation and root launcher host-env repair MUST evaluate requirement
markers for the active interpreter before invoking pip so universal lockfiles do not emit warnings
for packages that are not applicable on the current platform.

#### Scenario: platform-specific lock row does not reach pip on another platform

- GIVEN a universal lockfile contains a requirement with a marker that does not match the active
  interpreter
- WHEN the repo-owned requirements installer invokes pip for that lockfile
- THEN it MUST omit that requirement from the temporary pip input
- AND pip MUST NOT emit a marker-mismatch warning for that omitted requirement

#### Scenario: root launcher repairs a non-import-ready host env

- GIVEN the canonical host env is present but the command plane is not import-ready
- AND the universal lockfile contains a requirement with a marker that does not match the active
  interpreter
- WHEN the root `di-effect` launcher invokes pip to repair the host env
- THEN the launcher MUST pass pip a temporary marker-filtered requirements file
- AND pip MUST NOT receive the inapplicable lock row

#### Scenario: matching and unmarked requirements still install

- GIVEN a universal lockfile contains unmarked requirements and marker-matching requirements
- WHEN the repo-owned requirements installer invokes pip for that lockfile
- THEN those applicable requirements MUST remain in the pip input
- AND the tracked lockfile MUST remain unchanged

### Requirement: Mutation Preflight Is Fail-Closed

The transition runtime MUST expose mutation readiness as a fail-closed preflight payload until the
coordination, provider, rollback, and evidence gates are implemented.

#### Scenario: mutation preflight reports blockers

- GIVEN a governance or capability transition profile is selected
- WHEN mutation preflight is requested
- THEN the payload MUST report `status=blocked`, `mutation_supported=false`, and
  `mutation_executed=false`
- AND it MUST list concrete blockers for unsupported mutation, rollback, provider execution,
  provider persistence, and missing mutation-capable coordination gates

#### Scenario: apply readiness is separate from mutation readiness

- GIVEN local filesystem apply is available for proof/evidence/Chronicle/projection closure
- WHEN mutation preflight is requested for that profile
- THEN local apply support MUST NOT make mutation ready
- AND mutation readiness MUST remain blocked until a future governed change implements mutation,
  rollback, and provider persistence proof

### Requirement: Runtime Readiness Separates Current LTS From Future Runtime Activation

Runtime readiness MUST expose Python package support metadata and current verification-matrix
evidence as separate machine-readable facts. Root and package requires-python declarations MUST
state the durable Python 3.12 floor without an upper bound; tool.di_effect.python.max MUST remain
the maximum matrix version proven on 2026-07-13 rather than a package metadata cap.

#### Scenario: Python 3.12 epoch readiness reports terminal support window readiness

- GIVEN package runtime floors declare Python 3.12
- AND root policy declares Python 3.14 as the active maximum validated version
- AND root and every package requires-python declaration is >=3.12 with no upper bound
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report zero package floor blockers
- AND it MUST report zero root or package metadata-upper-bound blockers
- AND it MUST report the current validation maximum as Python 3.14
- AND it MUST NOT represent that validation maximum as a packaging support ceiling
- AND it MUST report zero compatibility-boundary blockers

#### Scenario: Python 3.12 epoch readiness blocks stale package upper bounds

- GIVEN root policy declares Python 3.14 as the active maximum validated version
- AND a root or package requires-python declaration contains a < or \<= upper bound
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report activation-required
- AND it MUST include a root or package metadata-upper-bound blocker with the concrete path
- AND a bound that includes Python 3.14 MUST still be treated as a blocker

### Requirement: Python 3.12 Epoch Runtime Uses Current Pydantic Validation Only

In the Python 3.12 terminal epoch, runtime readiness MUST treat the policy-owned Pydantic family as
the only supported validation surface and MUST NOT expose `parse_obj`-only helpers as current
runtime APIs.

#### Scenario: runtime-present pydantic path requires model_validate

- GIVEN a pydantic model integration is loaded through stdlib runtime-present validation helpers
- WHEN the model class exposes `model_validate`
- THEN the helper MUST validate through that callable
- AND the helper MUST use the policy-owned optional Pydantic dependency metadata

#### Scenario: parse_obj-only models are rejected

- GIVEN a model class exposes `parse_obj` but not `model_validate`
- WHEN a current runtime pydantic helper resolves a validator
- THEN resolution MUST fail closed instead of selecting the legacy callable

### Requirement: Python 3.12 Epoch Readiness Reports Active Terminal State

Python 3.12 epoch readiness MUST stop asking agents to run the epoch switch once root/package
activation blockers are closed.

#### Scenario: closed runtime blockers activate the epoch

- GIVEN package runtime floors declare Python 3.12
- AND package upper bounds include Python 3.14
- AND the root runtime policy minimum admits only the Python 3.12+ epoch
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report `active`
- AND the next action MUST direct agents toward governed post-LTS target topology work instead of
  the completed Python 3.12 epoch switch

#### Scenario: runtime blockers keep transition routing visible

- GIVEN any root runtime-window, package floor, or package upper-bound blocker remains
- WHEN Python 3.12 epoch readiness is emitted
- THEN the payload MUST report `activation-required`
- AND the next action MUST identify the first blocker gate without claiming provider, target
  backend, or Rust hot-path execution support

### Requirement: Post-LTS Target Topology Boundary Fails Closed

Post-LTS target topology readiness MUST expose a machine-readable boundary after Python 3.12 epoch
activation without treating target architecture evidence as provider, Rust, or target backend
execution support.

#### Scenario: active Python 3.12 epoch still blocks target topology activation

- GIVEN the Python 3.12 epoch state is `active`
- AND the quant target architecture contract validates
- WHEN post-LTS target topology readiness is emitted
- THEN the boundary status MUST be defined
- AND target topology activation MUST remain blocked
- AND Rust hot-path runtime, provider execution, provider persistence, network IO, and target
  backend execution claims MUST be false
- AND blockers MUST include Rust boundary parity, provider execution proof, and target backend
  execution proof gates

#### Scenario: invalid target contract blocks earlier than runtime promotion

- GIVEN the selected target architecture fails validation
- WHEN post-LTS target topology readiness is emitted
- THEN the boundary status MUST be invalid
- AND activation MUST remain blocked
- AND validation issues MUST be included as evidence-bearing blockers

### Requirement: CI Runtime Bootstrap Downloads Are Bounded And Staged

Hosted and local-emulator CI bootstrap scripts MUST route external HTTPS downloads through a
repo-owned staged download boundary before package key import, archive extraction, or executable
use.

#### Scenario: transient NodeSource key fetch is retried before GPG dearmor

- GIVEN hosted GitLab or a local CI emulator needs Node/npm for the declared Node 26 baseline
- WHEN the NodeSource key download fails transiently or returns an empty body
- THEN CI bootstrap MUST retry the key download with bounded attempt and timeout controls
- AND it MUST write the downloaded key to a staged file
- AND it MUST verify the staged key is non-empty before invoking GPG dearmor
- AND CI YAML MUST NOT stream `curl` output directly into `gpg`

#### Scenario: helper binary downloads are staged before extraction or use

- GIVEN hosted CI needs helper binaries such as actionlint, Taplo, shfmt, or gitleaks
- WHEN CI fetches those external release artifacts
- THEN it MUST use the repo-owned CI download helper with bounded attempt and timeout controls
- AND it MUST stage archives or binaries to a file before `tar`, `gzip`, `chmod`, or executable use
- AND CI YAML MUST NOT stream `curl` output directly into `tar` or `gzip`

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: hosted non-portability jobs stay on the root default Python

- GIVEN root policy declares `tool.di_effect.python.default`
- AND a hosted GitLab or GitHub CI job is not an explicit Python portability matrix job
- WHEN CI template policy tests evaluate hosted job runtime setup
- THEN GitLab non-matrix jobs MUST inherit the root default Python container image when they use a
  Python image
- AND GitHub non-matrix jobs that set up Python MUST use the root default Python version
- AND only explicit portability matrix jobs MAY use the full supported Python range

#### Scenario: pydantic optionality has an explicit promotion gate

- GIVEN Pydantic is used for runtime-present validation interop
- WHEN optional dependency policy is loaded
- THEN the policy MUST identify the owner package, optional extra, current Pydantic runtime family,
  and required validator callable
- AND the current Pydantic runtime family MUST be named `pydantic` while version safety stays
  enforced through the policy-declared floor
- AND moving Pydantic into a required dependency MUST require a live invariant, import-baseline
  proof, and dependency impact benchmark

#### Scenario: Cyclopts replacement remains benchmark-gated

- GIVEN Typer is the active repository CLI framework
- WHEN CLI framework policy is loaded
- THEN the policy MUST identify Cyclopts as a candidate framework with benchmark-required status
- AND migration MUST require command inventory parity, help/completion/exit-code parity, and
  benchmark evidence across supported Python minors

#### Scenario: CI config root is role-based policy

- GIVEN `.config/ci` owns hosted templates, project templates, local emulator configs, scripts, and
  policy data
- WHEN config-layout policy checks evaluate `.config/ci`
- THEN direct root files MUST be limited to `README.md`
- AND role directories MUST be declared by policy
- AND required CI helper, template, emulator, and policy files MUST exist under their role
  directories
- AND retired flat CI paths MUST be rejected before merge

#### Scenario: CI runtime policy check composes the existing owners

- GIVEN Python portability authority policy, package Python policy, config-layout policy, optional
  dependency policy, CLI framework policy, hosted CI templates, generated hosted CI projections, and
  local emulator configs exist
- WHEN `di-effect repo check config ci-runtime-policy` runs
- THEN it MUST validate non-portability CI Python defaults from the authority runtime default
- AND it MUST validate portability matrix Python lanes from the authority portability lanes
- AND it MUST validate Pydantic optionality and Cyclopts replacement gates from their existing
  policy owners
- AND it MUST validate `.config/ci` role-layout facts from config-layout policy
- AND it MUST NOT introduce a new Python-version, Pydantic, CLI-framework, or CI-layout policy file

#### Scenario: CI runtime policy keeps hosted non-portability jobs on authority Python

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares runtime default Python
  3.12
- AND a hosted GitLab or GitHub CI job is not an explicit Python portability matrix job
- WHEN CI template policy tests evaluate hosted job runtime setup
- THEN GitLab non-matrix jobs MUST inherit the authority default Python container image when they
  use a Python image
- AND GitHub non-matrix jobs that set up Python MUST use the authority default Python version
- AND only explicit portability matrix jobs MAY use the authority-declared portability lanes

#### Scenario: Python package policy mirrors the runtime authority

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares Python 3.12 as both the
  runtime floor and the default runtime
- AND it declares Python 3.12, Python 3.13, and Python 3.14 as portability lanes
- WHEN `di-effect repo check config ci-runtime-policy` evaluates `pyproject.toml`
- THEN `tool.di_effect.python.min` and `tool.di_effect.python.default` MUST match the authority
  runtime floor/default
- AND `tool.di_effect.python.ruff`, `tool.di_effect.python.mypy`, and `tool.di_effect.python.ty`
  MUST match the authority runtime floor
- AND `tool.di_effect.python.max` MUST match the highest authority-declared portability lane

#### Scenario: CI runtime helper resolves defaults from the authority

- GIVEN a CI job is not running in Python portability matrix mode
- WHEN `.config/ci/scripts/check_python_runtime.sh` computes the expected Python version
- THEN it MUST read the default runtime from
  `.config/tooling/repo/python_portability_authority.toml`
- AND it MUST reject a runtime that resolves to Python 3.13 or Python 3.14 unless the job is an
  explicit portability matrix lane

#### Scenario: CI runtime policy consumes the authority through a typed boundary

- GIVEN the CI runtime policy checker composes the Python portability authority
- WHEN it validates package Python policy, hosted CI, and local emulator surfaces
- THEN the authority payload consumed by helper functions MUST be typed by the fields required for
  validation
- AND the checker MUST NOT use a broad `Any` parameter or strict-audit suppression to consume the
  authority object

#### Scenario: optional pydantic lock family is policy-owned

- GIVEN `.config/tooling/repo/optional_dependencies.toml` declares Pydantic as the optional
  runtime-present validation surface
- WHEN `di-effect repo check config ci-runtime-policy` evaluates optional dependency posture
- THEN the active Pydantic runtime family name MUST be `pydantic` rather than a historical split
  identity name
- AND the base optional Pydantic requirement and lock MUST pin Pydantic at or above the
  policy-declared base floor
- AND every optional Pydantic profile lock that pins Pydantic MUST stay on the supported Pydantic
  major version
- AND versioned optional Pydantic requirement and lock artifacts outside the current family MUST be
  rejected before merge

#### Scenario: optional pydantic profile floor exceptions are bounded

- GIVEN an optional Pydantic profile lock pins Pydantic below the base optional Pydantic floor
- WHEN `di-effect repo check config ci-runtime-policy` evaluates optional dependency posture
- THEN the lower pin MUST match a policy-declared `profile_floor_exception`
- AND that exception MUST identify the optional profile group, the upstream dependency imposing the
  lower cap, the accepted version prefix, a rationale, and an expiry condition
- AND a declared exception without a matching lock file MUST be reported before merge

#### Scenario: Cyclopts migration proof gates are command-plane bound

- GIVEN `.config/tooling/repo/cli_framework.toml` identifies Typer as the active CLI framework and
  Cyclopts as a benchmark-required candidate
- WHEN `di-effect repo check cli framework` evaluates CLI framework policy
- THEN the policy MUST declare structured Cyclopts migration proof gates for command inventory
  parity, help and exit-code parity, shell-completion parity, and benchmark evidence
- AND every proof gate tool id MUST resolve to a registered command-plane command
- AND the benchmark evidence gate MUST reference the Python portability authority as its evidence
  scope rather than declaring a separate Python-version list

#### Scenario: CLI framework help parity uses a tracked semantic lock

- GIVEN `.config/tooling/repo/cli_framework.toml` identifies Typer as the active CLI framework and
  Cyclopts as a benchmark-required candidate
- WHEN `di-effect repo check cli framework` evaluates the help and exit-code parity proof gate
- THEN that proof gate MUST include both `repo.check.cli.smoke` and `repo.check.cli.help-contract`
- AND `di-effect repo check cli help-contract` MUST compare public command help exit codes, long
  options, short options, standalone `--version` advertisement, command identity, and source
  identity against a tracked lock
- AND the tracked lock MUST project from the command-plane inventory rather than redefining public
  command authority

#### Scenario: CI runtime policy composes CLI framework proof gates

- GIVEN the CI runtime policy check composes existing runtime decision owners
- WHEN `di-effect repo check config ci-runtime-policy` evaluates CLI framework replacement
  boundaries
- THEN it MUST reuse the structured CLI framework migration proof gate validation
- AND it MUST reject missing, renamed, or unregistered command-plane proof tools before merge

#### Scenario: active runtime guidance treats CI matrices as projections

- GIVEN active runtime guidance in accepted ADRs, rules, runbooks, onboarding docs, active guides,
  active planning docs, host projections, or CI README surfaces mentions Python runtime
  compatibility
- WHEN `di-effect repo check config ci-runtime-policy` runs
- THEN the guidance MUST treat `.config/tooling/repo/python_portability_authority.toml` as the
  Python runtime and portability-lane authority
- AND it MUST NOT name `tox.ini`, hosted CI matrices, or local emulator matrices as the Python or CI
  matrix SSOT
- AND accepted ADR compatibility blocks that mention the active Python runtime MUST link to the
  Python portability authority
- AND active Ruff or runbook guidance MUST NOT carry retired `Python 3.7+` runtime-floor notes
- AND archived history, generated docs, dependency-version examples, and release notes MAY retain
  historical Python-version evidence without redefining the active runtime contract

#### Scenario: optional Pydantic boundary composes owner package, generated artifacts, and hosted smoke

- GIVEN the optional dependency policy declares Pydantic as an optional runtime integration
- WHEN `di-effect repo check config ci-runtime-policy` runs
- THEN the configured owner package MUST keep Pydantic out of mandatory dependencies
- AND the configured owner package MUST expose the configured Pydantic extra with the configured
  Pydantic floor
- AND generated optional Pydantic requirement artifacts MUST match the root optional requirement
  profile set
- AND every optional Pydantic lock MUST pin the supported Pydantic major version, except for bounded
  policy-declared profile floor exceptions
- AND hosted GitLab and GitHub optional Pydantic smoke jobs MUST cover the same profile set as
  `pyproject.toml`

#### Scenario: Cyclopts replacement supports a bounded leaf pilot

- GIVEN Typer remains the active root command-plane framework
- WHEN CLI framework policy is loaded
- THEN the policy MUST identify Cyclopts as the global replacement candidate with benchmark-required
  status
- AND it MAY declare a bounded set of Cyclopts pilot command tool ids
- AND every command-plane entry using `cyclopts_app` MUST match the declared pilot command set
- AND undeclared Cyclopts command-plane bindings MUST be reported before merge
- AND global replacement MUST still require command inventory parity, help/completion/exit-code
  parity, and benchmark evidence across supported Python minors

#### Scenario: Cyclopts pilot command uses command-plane proof gates

- GIVEN a command-plane entry is declared as a Cyclopts pilot command
- WHEN CLI framework gates run
- THEN `di-effect repo check cli framework` MUST validate that the pilot tool id resolves to a
  registered command-plane command with `kind = "cyclopts_app"`
- AND `di-effect repo check cli help-contract` and `di-effect repo check cli smoke` MUST remain the
  public behavior proof for the pilot command
- AND the command MUST NOT require a new public root executable outside the `di-effect` command
  plane

#### Scenario: Cyclopts dependency preserves Python quality tooling

- GIVEN the Cyclopts pilot adds the official `docstring-parser` distribution to the dev toolchain
- WHEN `di-effect repo check quality pydoclint` runs through the repo-owned wrapper
- THEN pydoclint MUST install the shared docstring-parser compatibility boundary before importing
  upstream pydoclint modules
- AND the compatibility MUST NOT patch global Python startup
- AND the compatibility MUST be proven by focused runner tests and the fast policy pydoclint gate

#### Scenario: Cyclopts dependency preserves pydoclint parser compatibility

- GIVEN the Cyclopts pilot adds the official `docstring-parser` distribution to the dev toolchain
- AND the active parser surface already exposes a `many_yields` property
- WHEN `di-effect repo check quality pydoclint` runs through the repo-owned wrapper
- THEN the shared docstring-parser compatibility boundary MUST verify that `many_yields` projects
  generator returns before accepting the existing property
- AND incompatible existing yield properties MUST be replaced before upstream pydoclint imports
- AND wrapper tests MUST assert the repo-owned docstring-parser runtime adapter rather than the
  upstream `pydoclint.main` module
- AND the compatibility MUST NOT patch global Python startup

#### Scenario: Cyclopts pydoclint runner avoids repo-owned module execution

- GIVEN the Cyclopts pilot uses a repo-owned pydoclint compatibility runner
- WHEN the package-owned pydoclint wrapper launches that runner in a subprocess
- THEN the subprocess command MUST NOT invoke the runner as a repo-owned `python -m` module target
- AND runner guidance strings MUST NOT document repo-owned `python -m` invocation
- AND execution-boundary checks MUST remain clean for the runner callsite
- AND the runner MUST remain internal to `di-effect repo check quality pydoclint`

#### Scenario: Cyclopts pilot expansion is policy-bound

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN a command-plane command is migrated to `kind = "cyclopts_app"`
- THEN that command tool id MUST be present in the declared Cyclopts pilot command set
- AND `di-effect repo check cli framework` MUST report any undeclared Cyclopts command-plane binding
  before merge
- AND any migrated Cyclopts command that exposes `--config`, `--config-section`, or `--log-json`
  MUST use the governed Cyclopts prepared-callback helper so file/env defaults do not override
  explicit CLI tokens
- AND `di-effect repo check cli config` MUST reject migrated Cyclopts config surfaces that bypass
  that helper contract
- AND `di-effect repo check cli help-contract` MUST keep the migrated command's public help
  semantics synchronized with the tracked help lock
- AND `di-effect repo check cli smoke` MUST remain the public command behavior proof for the
  migrated leaf command

#### Scenario: pydantic optionality promotion gates are structured

- GIVEN `.config/tooling/repo/optional_dependencies.toml` keeps Pydantic optional for
  runtime-present validation
- WHEN optional dependency policy is checked
- THEN the policy MUST declare structured promotion proof gates for core invariants, import
  baseline, and dependency impact benchmarking
- AND each gate MUST declare coverage tokens, command-plane tool ids, and an evidence scope
- AND every declared tool id MUST resolve to a registered command-plane command
- AND Pydantic MUST NOT become mandatory until those promotion gates provide passing evidence

#### Scenario: Cyclopts pilot migration preserves read-only leaf side-effect boundaries

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN a read-only command-plane leaf is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect` command path
- AND config/env defaults MUST be applied through the governed Cyclopts prepared-callback helper
- AND explicit CLI tokens MUST continue to override config/env defaults
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface

#### Scenario: Cyclopts GitLab governance leaf preserves remote-observation controls

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.branch.gitlab-governance` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect repo branch gitlab-governance`
  command path
- AND retained GitLab observation payload options MUST apply config/env defaults through the
  governed Cyclopts prepared-callback helper
- AND explicit CLI tokens MUST continue to override config/env defaults
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface

#### Scenario: Cyclopts branch commit-message leaf preserves validation controls

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.branch.commit-messages` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect repo branch commit-messages`
  command path
- AND the retained `--range` option MUST apply config/env defaults through the governed Cyclopts
  prepared-callback helper
- AND explicit CLI tokens MUST continue to override config/env defaults
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface

#### Scenario: Hosted command-plane import readiness catches docstring-parser conflicts early

- GIVEN the hosted Python portability lane installs both Cyclopts and pydoclint dependencies
- AND those dependencies may resolve different distributions that share the `docstring_parser`
  import package
- WHEN runtime readiness or focused command-plane tests evaluate the command help surface
- THEN the repo-owned docstring-parser compatibility boundary MUST make pydoclint imports succeed
  with the official `docstring-parser` package installed
- AND delegated Cyclopts command-plane execution MUST install that compatibility before invoking app
  help or callback parsing
- AND the proof MUST cover the root command help path that loads command-plane registry entries
- AND the failure MUST be reproducible by a focused test before the broad hosted portability sweep
  is treated as the first detection point

#### Scenario: Cyclopts changed-scope paths leaf preserves read-only projection behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.changed-scope.paths` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain read-only and continue to print only the bound changed-scope path
  projection
- AND `--match-regex` and `--require-bound` behavior MUST preserve the existing exit-code contract
- AND config/env defaults MUST be applied through the governed Cyclopts prepared-callback helper so
  explicit CLI tokens continue to win
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface

#### Scenario: Cyclopts pilot command set changes include policy loader proof

- GIVEN `.config/tooling/repo/cli_framework.toml` changes the bounded Cyclopts pilot command set
- WHEN maintainers validate the CLI framework migration proof
- THEN the validation scope MUST include the policy loader default snapshot for
  `CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS`
- AND it MUST include the CLI framework policy interface checks that reject undeclared or
  misregistered Cyclopts command-plane bindings
- AND it MUST include command-plane Cyclopts pilot registration tests for the migrated command
- AND hosted portability suites MUST NOT be the first proof lane to discover stale policy-loader
  expectations for that pilot set

#### Scenario: Cyclopts artifact-defaults policy leaf preserves check behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.artifacts.defaults` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only policy check over artifact-default target policies
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface

#### Scenario: Cyclopts noncanonical-artifacts policy leaf preserves cache-backed check behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.artifacts.noncanonical` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only policy check over repository docs
- AND the migrated command MUST preserve noncanonical artifact-path marker findings
- AND fingerprint/cache-backed issue-check behavior MUST remain owned by the existing policy helpers
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface

#### Scenario: Cyclopts CLI config self-check leaf preserves config wiring enforcement

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.cli.config` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only self-check over command-plane config wiring sources
- AND fingerprint/cache-backed issue-check behavior MUST remain owned by the existing policy helpers
- AND the migrated self-check MUST satisfy the same governed Cyclopts prepared-callback helper
  contract that it enforces for other migrated commands
- AND it MUST continue to reject migrated Cyclopts config surfaces that bypass the helper contract
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface

#### Scenario: Cyclopts CLI framework self-check leaf preserves migration governance

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.cli.framework` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only self-check over CLI framework policy, command-plane
  binding kind, and migration proof-gate structure
- AND repeated `--path` inputs plus optional `--root` inputs MUST apply config/env defaults through
  the governed Cyclopts prepared-callback helper
- AND explicit CLI tokens MUST continue to override config/env defaults
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface

#### Scenario: Cyclopts dependency-consistency policy leaf preserves package metadata validation

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.dependencies.consistency` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only policy check over tracked package metadata
- AND dependency version conflicts, cross-package marker mismatches, intra-package marker
  mismatches, invalid requirements, and missing minimum-version findings MUST continue to be
  reported through the existing structured dependency-consistency outcome
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface

#### Scenario: Cyclopts dependency-floor policy leaf preserves requirements floor validation

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.dependencies.floor` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only policy check over tracked non-lock requirements files
- AND lock-file exclusion, no-input skip behavior, invalid requirement findings, and missing
  minimum-version findings MUST continue to be reported through the existing dependency-floor
  outcome
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface

#### Scenario: Cyclopts dependency lock-markers policy leaf preserves platform marker validation

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.dependencies.lock-markers` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only policy check over tracked requirements lock files
- AND platform-specific dependency entries without markers or with wrong marker tokens MUST continue
  to be reported through the existing lock-platform-marker issue outcome
- AND ignored lock-file lines, non-platform-specific packages, hint text, usage text, and issue
  wording MUST remain stable
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface

#### Scenario: Cyclopts path policy leaves preserve delegated path governance checks

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.paths.glob-selectors` and `repo.check.paths.resolution-wrappers` are migrated to
  `kind = "cyclopts_app"`
- THEN each command tool id MUST be present in the declared pilot command set
- AND both commands MUST remain read-only policy checks over the existing path-governance surfaces
- AND path-glob selector issues MUST continue to be collected through the existing
  `collect_path_glob_selector_issues` helper
- AND path-resolution wrapper issues MUST continue to be collected through the existing
  `collect_path_resolution_wrapper_issues` helper
- AND hint text, usage text, issue rendering, and success/failure exit behavior MUST remain stable
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated commands
  without adding a new executable surface

#### Scenario: Cyclopts command-surface policy leaves preserve delegated executable-surface governance checks

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.policy.entrypoint-bootstrap` and `repo.check.policy.tool-shells` are migrated to
  `kind = "cyclopts_app"`
- THEN each command tool id MUST be present in the declared pilot command set
- AND both commands MUST remain read-only policy checks over the existing command-surface governance
  helpers
- AND direct-run bootstrap issues MUST continue to be collected through the existing
  `collect_entrypoint_bootstrap_issues` helper
- AND tool-shell classification issues MUST continue to be collected through the existing
  `collect_tool_shell_surface_issues` helper
- AND hint text, usage text, issue rendering, and success/failure exit behavior MUST remain stable
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated commands
  without adding a new executable surface

#### Scenario: Cyclopts optional dependency policy leaves preserve optionality validation

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.dependencies.optional-extras` and `repo.check.dependencies.optional-usage` are
  migrated to `kind = "cyclopts_app"`
- THEN each command tool id MUST be present in the declared pilot command set
- AND both commands MUST remain read-only policy checks over tracked package optional dependency
  metadata and source usage
- AND optional group MECE validation, `all` extra alignment, optional usage scanning, mismatch
  rendering, hint text, and success/failure exit behavior MUST remain stable
- AND `optional-extras` MUST retain its `--root` override while applying config/env defaults through
  the governed Cyclopts prepared-callback helper
- AND `optional-usage` MUST retain its `--verbose` option while applying config/env defaults through
  the governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated commands
  without adding a new executable surface

#### Scenario: Governance authority check leaves preserve read-only Cyclopts pilot boundaries

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN a read-only governance authority check leaf is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect` command path
- AND same-module ownership for related governance authority checks MUST be preserved through
  command registry app attributes rather than public wrapper modules
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface

#### Scenario: Layout authority check leaves preserve read-only Cyclopts pilot boundaries

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN a read-only layout authority check leaf is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect` command path
- AND same-module ownership for related layout authority checks MUST be preserved through command
  registry app attributes rather than public wrapper modules
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface

#### Scenario: Governance language check leaves preserve read-only Cyclopts pilot boundaries

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN a read-only governance language residue check leaf is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect` command path
- AND issue collection and terminology policy ownership MUST remain in the existing package-owned
  governance language modules
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface

#### Scenario: Cyclopts governance language help delegation proof uses public help text

- GIVEN a governance language check leaf has been migrated to `kind = "cyclopts_app"`
- WHEN repo command help delegation tests assert the public `--help` output
- THEN the proof token MUST come from the stable Cyclopts public help text
- AND the proof MUST NOT require legacy `RootIssueCheck` title text to appear as the help summary

#### Scenario: Cyclopts artifact-root policy leaf preserves root hygiene behavior

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.artifacts.root` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect repo check artifacts root` path
- AND root-artifact collection, tracked-under-ignored auditing, transient root-pycache cleanup, and
  volatile host chat handoff index cleanup MUST remain owned by the existing package module
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, help-contract, and smoke proof gates MUST prove the migrated
  command without adding a new executable surface

#### Scenario: Cyclopts backup-residue policy leaf preserves residue hygiene behavior

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.artifacts.backup-residue` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public
  `di-effect repo check artifacts backup-residue` path
- AND tracked backup-artifact detection, runtime residue cleanup, disposable `var/` cleanup, and
  git-stash residue reporting MUST remain owned by the existing package module
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, help-contract, and smoke proof gates MUST prove the migrated
  command without adding a new executable surface

#### Scenario: Cyclopts layout Python leaves preserve layout gate behavior

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.layout.governed-python`, `repo.check.layout.python-blank-lines`, and
  `repo.check.layout.package-pyproject` are migrated to `kind = "cyclopts_app"`
- THEN each command tool id MUST be present in the declared pilot command set
- AND each migrated command MUST keep its prior public `di-effect repo check layout ...` path
- AND `governed-python` MUST preserve changed-scope resolution and module-layout coverage detection
  through the existing package module
- AND `python-blank-lines` MUST preserve changed-scope resolution, explicit path selection, and
  consecutive blank-line issue rendering through the existing package module
- AND `package-pyproject` MUST preserve `--package` and `-p` selection behavior through the existing
  package module
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, help-contract, smoke, and focused callback tests MUST prove the
  migrated commands without adding a new executable surface

#### Scenario: Cyclopts boundary root issue leaves preserve boundary check behavior

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.boundaries.execution`, `repo.check.boundaries.generic-private-slabs`,
  `repo.check.boundaries.require-callable`, and `repo.check.boundaries.text` are migrated to
  `kind = "cyclopts_app"`
- THEN each command tool id MUST be present in the declared pilot command set
- AND each migrated command MUST keep its prior public `di-effect repo check boundaries ...` path
- AND `execution` MUST preserve execution-boundary issue collection through the existing package
  module
- AND `generic-private-slabs` MUST preserve fingerprint cache behavior through the existing package
  module
- AND `require-callable` MUST preserve callable usage scanning across adapter, contract, and plugin
  targets through the existing package module
- AND `text` MUST preserve fingerprint cache behavior and dynamic guidance hints through the
  existing package module
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, help-contract, smoke, and focused callback tests MUST prove the
  migrated commands without adding a new executable surface

#### Scenario: Cyclopts boundary path leaf preserves positional scope behavior

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.boundaries.execution-surface-private-access` is migrated to
  `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST keep its prior public
  `di-effect repo check boundaries execution-surface-private-access [PATH ...]` path
- AND positional `PATH ...` arguments MUST be passed to the existing root issue-check behavior
  without being rewritten by config/env defaults
- AND execution-surface private-access issue collection MUST remain in the existing package module
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, help-contract, smoke, and focused positional callback tests MUST
  prove the migrated command without adding a new executable surface

#### Scenario: Cyclopts boundary path leaf tests preserve wrapper/check split

- GIVEN `repo.check.boundaries.execution-surface-private-access` exposes `main` as a Cyclopts app
  entrypoint
- AND the semantic root issue-check declaration remains available as `_CHECK`
- WHEN focused tests patch collector behavior or root resolution for the path-scope regression
- THEN they MUST patch the semantic `_CHECK` declaration
- AND they MUST still invoke the public `main` entrypoint with positional path arguments
- AND they MUST prove those path arguments reach the existing execution-surface private-access
  collector adapter
- AND they MUST NOT require `main` to become a `RootIssueCheck` facade again

#### Scenario: optional pydantic profile floor exceptions are active and bounded

- GIVEN `.config/tooling/repo/optional_dependencies.toml` declares a
  `pydantic.lock_policy.profile_floor_exception`
- WHEN `di-effect repo check config ci-runtime-policy` evaluates optional dependency posture
- THEN the exception MUST identify an optional Pydantic profile lock group
- AND the matching profile lock MUST pin Pydantic below the base optional Pydantic floor with the
  declared accepted version prefix
- AND the matching profile lock MUST lock the upstream dependency named by the exception
- AND an exception whose matching profile lock pins Pydantic at or above the base floor MUST be
  reported as stale before merge

#### Scenario: JSON-rendering quality check migrates as a bounded Cyclopts leaf

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.check.quality.json-rendering` in
  the Cyclopts pilot command set
- AND the command registry binds `repo.check.quality.json-rendering` as `cyclopts_app`
- WHEN an operator runs `di-effect repo check quality json-rendering`
- THEN the command MUST parse through the governed Cyclopts helper contract
- AND it MUST preserve `--changed-only`, `--base`, `--head`, `--targets-file`, and positional scoped
  path behavior
- AND it MUST preserve command-plane `--config`, `--config-section`, and `--log-json` controls
- AND it MUST evaluate the canonical JSON-rendering collector through the shared scoped issue-check
  lifecycle so fingerprint cache, repo-state cache, issue report, and hint text ownership remain
  shared
- AND CLI framework checks, config checks, help-contract checks, smoke checks, and focused runtime
  tests MUST reject mismatches between the registry, pilot authority, parser contract, and runtime
  behavior

#### Scenario: Cyclopts pilot command set changes include interface snapshot proof

- GIVEN `.config/tooling/repo/cli_framework.toml` changes the bounded Cyclopts pilot command set
- WHEN maintainers validate the CLI framework migration proof
- THEN the validation scope MUST include the policy loader default snapshot for
  `CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS`
- AND it MUST include the CLI framework interface snapshot that proves the interface check consumes
  the same pilot command tuple
- AND it MUST include command-plane Cyclopts pilot registration tests for the migrated command
- AND pre-push changed tests MUST reject stale interface expectations before remote publication

#### Scenario: Cyclopts scoped-check migrations split public entrypoint proof from lifecycle proof

- GIVEN a scoped issue-check command migrates its public `main` to a Cyclopts app
- AND the command still delegates runtime behavior to a shared `ScopedIssueCheck` lifecycle
- WHEN focused tests validate the migrated command
- THEN legacy generic tests that require `main` itself to be a `ScopedIssueCheck` MUST no longer
  include that migrated command
- AND the command's semantic owner tests MUST prove the shared scoped lifecycle declaration remains
  present
- AND the command's semantic owner tests MUST prove the public Cyclopts entrypoint still passes
  changed-scope arguments into that lifecycle

#### Scenario: Cyclopts OpenSpec artifact-path leaf preserves cache-backed gate behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.openspec.check.artifact-paths` in
  the Cyclopts pilot command set
- AND the command registry binds `repo.openspec.check.artifact-paths` as `cyclopts_app`
- WHEN an operator runs `di-effect repo openspec check artifact-paths`
- THEN the command MUST parse through the governed Cyclopts helper contract
- AND it MUST preserve command-plane `--config`, `--config-section`, and `--log-json` controls
- AND it MUST forward those controls through the existing OpenSpec host-env reexec helper
- AND it MUST preserve the existing artifact-path inspection, fingerprint cache, issue report, and
  hint text behavior
- AND CLI framework checks, help-contract checks, smoke checks, and focused runtime tests MUST
  reject mismatches between the registry, pilot authority, parser contract, and runtime behavior

#### Scenario: Cyclopts pilot expansion uses the command-plane reader as closure authority

- GIVEN the bounded Cyclopts pilot command set is the policy authority for migrated leaf commands
- WHEN maintainers expand the pilot set
- THEN they MUST validate the pilot set through the repository CLI framework checker
- AND they MUST NOT classify pilot entries with ad hoc path-derived catalog scripts
- AND CLI framework policy snapshots MUST prove the expanded pilot set matches the command-plane
  reader's live Cyclopts bindings

#### Scenario: Cyclopts OpenSpec capability-profile leaf preserves validation behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.openspec.check.capability-profiles`
  in the Cyclopts pilot command set
- AND the command registry binds `repo.openspec.check.capability-profiles` as `cyclopts_app`
- WHEN an operator runs `di-effect repo openspec check capability-profiles`
- THEN the command MUST parse through the governed Cyclopts helper contract
- AND it MUST preserve command-plane `--config`, `--config-section`, and `--log-json` controls
- AND it MUST forward those controls through the existing OpenSpec host-env reexec helper
- AND it MUST preserve the existing capability-profile loading, live capability catalog validation,
  issue report, success report, and load-error behavior
- AND CLI framework checks, help-contract checks, smoke checks, and focused runtime tests MUST
  reject mismatches between the registry, pilot authority, parser contract, and runtime behavior

#### Scenario: Cyclopts OpenSpec change-completeness leaf preserves lifecycle gate behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.openspec.check.change-completeness`
  in the Cyclopts pilot command set
- AND the command registry binds `repo.openspec.check.change-completeness` as `cyclopts_app`
- WHEN an operator runs `di-effect repo openspec check change-completeness`
- THEN the command MUST parse through the governed Cyclopts helper contract
- AND it MUST preserve command-plane `--config`, `--config-section`, and `--log-json` controls
- AND it MUST forward those controls through the existing OpenSpec host-env reexec helper
- AND it MUST preserve no-active-change skip behavior, clean active-change success behavior,
  advisory warning reports, blocking error reports, workspace consistency checks, and routing
  governance finding classification
- AND CLI framework checks, help-contract checks, smoke checks, and focused runtime tests MUST
  reject mismatches between the registry, pilot authority, parser contract, and runtime behavior

#### Scenario: Cyclopts OpenSpec diff and delta leaves preserve validation behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.openspec.check.live-spec-diff` and
  `repo.openspec.check.spec-deltas` in the Cyclopts pilot command set
- AND the command registry binds both OpenSpec check commands as `cyclopts_app`
- WHEN an operator runs `di-effect repo openspec check live-spec-diff` or
  `di-effect repo openspec check spec-deltas`
- THEN each command MUST parse through the governed Cyclopts helper contract
- AND each command MUST preserve command-plane `--config`, `--config-section`, and `--log-json`
  controls
- AND each command MUST forward those controls through the existing OpenSpec host-env reexec helper
- AND `live-spec-diff` MUST preserve no-change skip behavior, live spec scope checks, and explicit
  removal or rename delta handling
- AND `spec-deltas` MUST preserve no-change skip behavior, no-code skip behavior, changed-surface
  aggregation, missing-delta failures, and validation failure reporting
- AND CLI framework checks, help-contract checks, smoke checks, and focused runtime tests MUST
  reject mismatches between the registry, pilot authority, parser contract, and runtime behavior

#### Scenario: Cyclopts Python quality wrappers preserve policy execution behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.check.quality.ruff`,
  `repo.check.quality.ty`, `repo.check.quality.mypy`, `repo.check.quality.pydoclint`,
  `repo.check.quality.docstr-coverage`, and `repo.check.quality.docformatter` in the Cyclopts pilot
  command set
- AND the command registry binds those quality commands as `cyclopts_app`
- WHEN an operator runs any migrated Python quality wrapper through the command plane
- THEN the wrapper MUST parse through the governed Cyclopts helper contract
- AND it MUST preserve command-plane `--config`, `--config-section`, and `--log-json` controls
- AND wrappers with `--targets-file` MUST preserve scoped target-file expansion before invoking
  their existing runner
- AND `ruff` MUST preserve `check` and `format --check` behavior
- AND `ty` MUST preserve `--warn-only`, Python runtime support checks, and target batching
- AND `mypy` MUST preserve `--daemon` and `--no-daemon` behavior, cache behavior, and Python target
  resolution
- AND `pydoclint` MUST preserve `--explain-policy`, scope validation, and cache behavior
- AND `docstr-coverage` MUST preserve `--docstr-config`, `--output`, `--explain-policy`, scope
  validation, and cache behavior
- AND `docformatter` MUST preserve Python 3.14 skip behavior and option-like tail forwarding
- AND CLI framework checks, help-contract checks, smoke checks, and focused runtime tests MUST
  reject mismatches between the registry, pilot authority, parser contract, and runtime behavior

#### Scenario: agent-harness governance command updates help projection lock

- GIVEN a newly registered agent-harness governance check command exists on the command plane
- WHEN protected branch publication evaluates CLI help-contract parity
- THEN `resources/locks/cli-help-contract.lock.json` MUST include that command's public help
  projection
- AND the lock MUST be refreshed through `di-effect repo check cli help-contract --write`

#### Scenario: profile-repair maintenance command updates help projection lock

- GIVEN a newly registered OpenSpec profile-repair maintenance command exists on the command plane
- WHEN protected branch publication evaluates CLI help-contract parity
- THEN `resources/locks/cli-help-contract.lock.json` MUST include that command's public help
  projection
- AND the lock MUST be refreshed through `di-effect repo check cli help-contract --write`

#### Scenario: optional pydantic runtime family uses current naming

- GIVEN `.config/tooling/repo/optional_dependencies.toml` declares the active optional Pydantic
  surface
- WHEN `di-effect repo check config ci-runtime-policy` evaluates optional dependency posture
- THEN the policy MUST use `pydantic` as the active runtime family name
- AND it MUST NOT use a version-suffixed or split identity family name as current policy identity
- AND the checker MUST continue to enforce the policy-declared Pydantic base floor and
  `model_validate` validator requirement
- AND generated artifacts for version-suffixed optional Pydantic families MUST remain rejected

### Requirement: Command-Plane Catalog Changes Frontload Focused Contract Tests

Runtime readiness MUST route CLI framework pilot policy and command-plane registry payload changes
to focused local changed-scope tests that prove command-kind catalog expectations before hosted
portability lanes become the first detector.

#### Scenario: CLI framework pilot policy edits select command-plane closure tests

- GIVEN `.config/tooling/repo/cli_framework.toml` changes the bounded Cyclopts pilot command set
- WHEN changed-scope test selection computes focused tests for the edit
- THEN it MUST include the CLI framework policy loader tests
- AND it MUST include the CLI framework policy interface tests
- AND it MUST include command-plane registry catalog contract tests
- AND it MUST include command-plane Cyclopts pilot registration tests

#### Scenario: command-plane registry payload edits select registry closure tests

- GIVEN a command-plane registry manifest or extension payload changes under the CLI package-owned
  registry data
- WHEN changed-scope test selection computes focused tests for the edit
- THEN it MUST include command-plane registry catalog contract tests
- AND it MUST include command-plane Cyclopts pilot registration tests
- AND hosted portability suites MUST NOT be the first proof lane to discover stale command-kind
  expectations for that payload change

#### Scenario: CLI framework pilot policy edits update policy-loader snapshots

- GIVEN `.config/tooling/repo/cli_framework.toml` changes the bounded Cyclopts pilot command set
- WHEN changed-scope tests validate the edit before publication
- THEN the validation scope MUST include the CLI framework policy-loader default snapshot
- AND it MUST include the CLI framework interface snapshot
- AND both snapshots MUST contain the same migrated pilot command tuple
- AND local pre-push changed tests MUST reject stale policy-loader expectations before remote
  publication

### Requirement: CI Bootstrap Downloads Are Cache-Owned

CI bootstrap helpers MUST keep Python package index selection and release-binary archive downloads
under repo-owned helpers so repeated external download stalls are blocked by template, emulator, and
helper contract tests before CI execution.

#### Scenario: Python dependency bootstrap binds pip and uv to one selected index

- GIVEN a hosted CI job runs the repo-owned Python dependency helper
- WHEN the helper bootstraps tools or installs locked requirements
- THEN it MUST derive `PIP_INDEX_URL` and `UV_DEFAULT_INDEX` from one selected CI package-index
  input
- AND uv-based requirements installs MUST pass the selected default index explicitly
- AND the helper MUST remain overridable by CI environment variables for provider-specific mirrors

#### Scenario: local emulators bind the selected package index before dependency install

- GIVEN a local GitLab or GitHub act emulator runs the fast proof lane
- WHEN it bootstraps Python dependencies through the repo-owned helper
- THEN it MUST set `DI_EFFECT_CI_PYTHON_INDEX_URL` before the helper runs
- AND the helper MUST bind pip and uv to that selected index

#### Scenario: release binary tools install through the shared cache helper

- GIVEN a hosted CI job needs a release binary such as `actionlint`, `taplo`, `shfmt`, or `gitleaks`
- WHEN the job bootstraps that tool
- THEN it MUST call the shared CI binary-tool helper
- AND the helper MUST download archives through the bounded retry download helper into a stable
  cache directory
- AND the executable MUST be linked into `var/tools/ci/bin`
- AND hosted template tests MUST reject inline archive extraction blocks that bypass the helper

### Requirement: GitLab Default Proof Lanes Avoid Pre-Check Apt Bootstrap

GitLab default proof lanes MUST use the active runtime-floor Python image rather than the slim image
so checkout bootstrap tools are available before repository-owned checks run.

#### Scenario: local GitLab emulator matches the hosted default proof image

- GIVEN the local GitLab fast emulator runs the default proof lane
- WHEN it starts from the configured CI image
- THEN it MUST use `python:3.12`
- AND the CI runtime policy checker MUST reject `python:3.12-slim` for that lane
- AND Python 3.13 and Python 3.14 MUST remain portability matrix images only

### Requirement: Dependency And Tooling Versions Track Supported Latest Stable

Runtime readiness surfaces MUST keep Python 3.12+ dependency declarations, development tooling, CI
bootstrap tools, optional catalog facts, npm-managed tool locks, and Docker Compose runtime image
tags aligned with supported stable versions that remain compatible with repository policy and
upstream resolver or registry constraints.

#### Scenario: latest stable dependency surfaces are generated consistently

- GIVEN maintainers update Python dependency and tooling declarations for Python 3.12+
- WHEN generated requirements, package requirements, and lockfiles are refreshed
- THEN the generated files MUST match their tracked SSOT inputs
- AND latest stable candidates that cannot resolve MUST be documented as explicit compatibility
  exceptions with resolver evidence

#### Scenario: runtime image upgrades preserve pullable compose stacks

- GIVEN maintainers update Docker Compose runtime image tags
- WHEN the compose configurations are rendered with the tracked tools env example
- THEN every tracked compose file MUST remain parseable
- AND image tags that are not upgraded MUST have a compatibility or manifest-availability reason

#### Scenario: CI bootstrap tools stay on current stable releases

- GIVEN hosted CI or Dockerfile bootstrap logic pins external tool versions
- WHEN those pins are updated
- THEN the corresponding hosted template or generated CI surface MUST remain synchronized
- AND the pinned release artifacts MUST be available from the upstream registry or release source

#### Scenario: generated requirements state projection authority

- GIVEN generated development, optional, and package-local requirements files are refreshed
- WHEN those files are written
- THEN their headers MUST state that pyproject metadata is the source of truth
- AND their headers MUST identify the file as an install or compatibility projection rather than a
  dependency authority

#### Scenario: optional profile roles describe resolver lanes

- GIVEN optional profile groups are declared for broad ecosystem compatibility checks
- WHEN runtime readiness or requirement documentation describes those profiles
- THEN each profile role MUST describe the resolver-lane boundary
- AND profile role text MUST NOT imply framework admission into the semantic architecture

#### Scenario: managed MCP venv follows the Python 3.12 floor

- GIVEN the MCP runtime is asked to create or use a managed venv
- WHEN the selected interpreter reports a version below Python 3.12
- THEN managed venv resolution MUST fail closed with a Python 3.12 floor message
- AND callers MAY still choose a compliant interpreter explicitly

#### Scenario: active dependency guidance removes removed-runtime residue

- GIVEN active ADRs, runbooks, and helper tests describe optional tooling dependencies
- WHEN they reference Python runtime compatibility
- THEN they MUST describe the repository Python 3.12+ floor and portability lanes
- AND they MUST NOT preserve Python 3.7, 3.8, 3.10, or 3.11 language as active compatibility policy

#### Scenario: governance helper models use canonical attrs declarations

- GIVEN runtime-readiness policy helpers are touched while maintaining dependency projection
  boundaries
- WHEN they need immutable value objects
- THEN they MUST use the repository-standard `attrs.frozen` declaration style
- AND they MUST NOT introduce a parallel dataclass style for the same policy-helper layer

#### Scenario: stable-version sweep refreshes generated dependency and tooling mirrors

- GIVEN maintainers perform a repository-wide stable-version dependency and tooling sweep for the
  Python 3.12+ support window
- WHEN direct dependency metadata, generated requirements, optional catalog facts, npm lock data,
  and local runtime image tags are refreshed
- THEN generated requirements and lock files MUST resolve under the active Python 3.12+ support
  window
- AND dev tool pins, pre-commit-managed hooks, npm tool locks, and Docker Compose image tags MUST
  either advance to the current stable compatible version or keep an explicit compatibility
  rationale
- AND mirrored provider package facts MUST match the direct requirement version recorded by the
  owning package metadata

### Requirement: Development Requirement Fixtures Track Locked Tooling Projections

Runtime readiness proof fixtures MUST compare Python 3.12+ development tooling declarations against
the current generated requirements and lock projections, including Python version markers that
exclude unsupported Python versions.

#### Scenario: docformatter fixture follows generated Python 3.14 boundary

- GIVEN maintainers refresh development tooling requirements and lock projections
- AND a tool such as `docformatter` is constrained away from Python 3.14 by the generated surfaces
- WHEN repository tests assert the generated dev requirements and lock projections
- THEN the expected package version MUST match the generated projection
- AND the expected Python marker MUST preserve the tracked exclusion boundary
- AND removed transitive dependencies MUST NOT be required only to preserve historical lock contents

### Requirement: Whole-Repo Runtime Semantics Use DI-Effect Grammar

New terminal runtime semantics MUST lower through the repository DI-Effect execution grammar instead
of preserving command-local, runner-local, policy-local, adapter-local, or package-local execution
dialects. The grammar is declaration, normalized artifact or typed contract, typed IR,
`EffectProgram`, injected handler environment, `Result`, event publication, evidence bundle, and
Chronicle fact.

#### Scenario: terminal runtime surfaces keep parser and semantics separate

- GIVEN maintainers add or migrate a CLI command, MCP tool, policy gate, proof runner, governance
  runtime, adapter call, or capability execution surface
- WHEN the surface owns semantic decisions rather than pure presentation or provider translation
- THEN the semantic behavior MUST be represented as a pure function, `Computation`, or
  `EffectProgram` that returns `Result`
- AND parser shells, projection shells, and provider adapters MUST NOT own subject meaning,
  transition semantics, policy authority, or Chronicle facts

#### Scenario: event and clock services are injected runtime capabilities

- GIVEN a terminal runtime path emits lifecycle events, evidence refs, stream descriptors,
  OpenLineage or OTel projections, or Chronicle candidate facts
- WHEN the path needs time or event publication
- THEN it MUST use an injected clock and event bus or a documented bridge over the core event
  envelope and hook surfaces
- AND raw local time, ad hoc log lines, or provider event streams MUST NOT become semantic authority
  or Chronicle truth

#### Scenario: existing imperative surfaces migrate by subject and deletion target

- GIVEN an existing command, runner, policy, adapter, or capability package still uses imperative
  local sequencing
- WHEN maintainers migrate it toward terminal style
- THEN the migration MUST name the subject owner, target DI-Effect owner, contract or IR authority,
  event and clock binding, proof closure, and local mechanism deletion target
- AND broad mechanical rewrites without subject ownership and proof closure MUST NOT be treated as
  terminal convergence

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: core owns minimal event and clock substrate

- GIVEN maintainers need a runtime path to publish lifecycle events or obtain runtime time
- WHEN the path is implemented as a DI-Effect effect environment
- THEN the environment MUST receive a core `Clock` and `EventBus` capability or a documented bridge
  over those contracts
- AND hook, telemetry, lineage, stream, evidence, and Chronicle adapters MUST remain transports or
  projections over canonical event envelopes rather than parallel event authorities

#### Scenario: governance planning emits lifecycle events through injected capabilities

- GIVEN governance planning resolves subjects, decides reuse, selects proofs, builds a transition
  plan, and validates the plan
- WHEN `plan_governance_transition()` runs with an injected event bus and deterministic clock
- THEN each successful stage MUST publish a canonical event envelope with the injected timestamp and
  governance context
- AND the event order MUST follow the semantic planning order from subject resolution through plan
  validation

#### Scenario: event publication failure stays in the Result channel

- GIVEN a governance runtime path injects an event bus that rejects publication or returns a
  non-`Result` value
- WHEN a lifecycle event is published
- THEN the governance effect MUST return a typed `GovernanceError` in `Result.failure`
- AND the failure MUST include the event name and failed stage rather than being hidden in an ad hoc
  log line or provider-specific exception path

#### Scenario: OpenLineage command supplies event time from the core clock boundary

- GIVEN `di-effect tools lineage emit-openlineage` builds a sample OpenLineage event
- WHEN the command constructs the event payload
- THEN it MUST obtain the event timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the OpenLineage adapter's explicit `event_time` input
- AND the OpenLineage adapter MUST remain a provider payload projection rather than owning command
  runtime time

#### Scenario: data-map snapshot generation supplies snapshot time from the core clock boundary

- GIVEN the package-owned data-map snapshot generation runtime builds a JSON snapshot artifact
- WHEN it constructs the snapshot payload
- THEN it MUST obtain the snapshot timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the snapshot builder's explicit `snapshot_time` input
- AND the data-map snapshot builder MUST remain an artifact projection helper rather than owning
  command runtime time

#### Scenario: control-plane audit CLI supplies generated time from the core clock boundary

- GIVEN the OpenSpec control-plane audit CLI builds generated evidence artifacts
- WHEN it constructs the audit payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the audit report builder's explicit `generated_at` input
- AND the audit report builder MUST remain a projection helper rather than owning CLI runtime time

#### Scenario: OpenSpec routing projection CLIs supply generated time from the core clock boundary

- GIVEN the OpenSpec routing-signals and profile-repair plan CLIs build derived evidence artifacts
- WHEN they construct generated JSON payloads
- THEN they MUST obtain generated timestamps from a core `Clock` boundary
- AND they MUST preserve canonical UTC timestamp rendering for the payload fields
- AND routing snapshot, profile-repair planning, and rendering helpers MUST remain projection
  helpers rather than owning CLI runtime time

#### Scenario: resource catalog generation supplies generated time from the core clock boundary

- GIVEN resource catalog generation builds registry and lock artifacts from resource pack entries
- WHEN it constructs registry and lock payloads
- THEN it MUST obtain default generated timestamps from a core `Clock` boundary
- AND it MUST pass those timestamps through the registry and lock builders' explicit `generated_at`
  inputs
- AND check mode MUST continue to preserve existing artifact timestamps rather than forcing a fresh
  runtime timestamp

#### Scenario: quality-tool inventory generation supplies generated time from the core clock boundary

- GIVEN quality-tool inventory generation builds derived JSON and Markdown artifacts
- WHEN it constructs the inventory payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the payload builder's explicit `generated_at_utc` input
- AND inventory collection, rendering, fingerprint caching, and artifact comparison MUST remain
  projection helpers rather than owning CLI runtime time

#### Scenario: repo ontology generation supplies generated time from the core clock boundary

- GIVEN RepoOS ontology generation builds derived JSON and Markdown artifacts
- WHEN it constructs the ontology payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the payload builder's explicit `generated_at_utc` input
- AND ontology loading, view compilation, rendering, rules-root projection, and artifact comparison
  MUST remain projection helpers rather than owning CLI runtime time

#### Scenario: compliance-diff report generation supplies generated time from the core clock boundary

- GIVEN compliance-diff generation builds a derived JSON governance report
- WHEN it constructs the diff report payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the report builder's explicit `generated_at` input
- AND compliance report loading, diff calculation, check-mode timestamp preservation, and artifact
  writing MUST remain projection helpers rather than owning command runtime time

#### Scenario: handoff recovery contract generation supplies generated time from the core clock boundary

- GIVEN handoff recovery reporting builds a derived control-plane contract artifact
- WHEN it constructs the recovery contract payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the contract builder's explicit `generated_at_utc` input
- AND handoff-batch discovery, document signal extraction, integrity payload shaping, artifact
  writing, and runtime validation MUST remain projection helpers rather than owning command runtime
  time

### Requirement: Governance Runtime Records Use Injected Clock

Governance runtime outcome construction MUST use the injected core `Clock` as the time source for
runtime records. Runtime records MUST NOT obtain local wall-clock time independently when an effect
environment already provides a clock capability.

#### Scenario: runtime outcome records share one injected timestamp

- GIVEN `GovernanceTransitionRuntime.run_intent()` has produced a governance plan
- WHEN it builds the transition run, evidence bundle metadata, outcome metadata, and Chronicle
  candidate payload
- THEN those records MUST use one timestamp from the injected runtime clock
- AND the timestamp MUST be deterministic under a frozen clock

#### Scenario: runtime clock failure stays in the Result channel

- GIVEN a governance runtime environment has an injected clock that fails
- WHEN the runtime envelope attempts to build outcome records
- THEN the runtime MUST return `Result.failure` with a typed `GovernanceError`
- AND the failure details MUST name `clock.utc_now`

### Requirement: EventBus Adoption Is Subject-Gated

Terminal runtime event adoption MUST start from the core `EventBus` and `EventEnvelope` substrate
before selecting a transport, log sink, telemetry exporter, lineage exporter, MCP stream, evidence
writer, or Chronicle projection. EventBus adoption MUST be subject-gated and MUST delete or demote
the local event dialect it replaces.

#### Scenario: event semantics publish before projection

- GIVEN a runtime surface emits a semantic lifecycle event for governance, proof, agent, tooling, or
  capability execution
- WHEN maintainers migrate that surface toward terminal style
- THEN the semantic stage MUST build a canonical `EventEnvelope` and publish it through an injected
  `EventBus` or documented bridge
- AND JSONL rows, OpenTelemetry spans, OpenLineage events, MCP stream rows, evidence bundles, and
  Chronicle candidates MUST remain downstream projections or judged outputs

#### Scenario: projection adapters do not become parallel event authorities

- GIVEN a hook plugin, telemetry exporter, lineage exporter, MCP event stream, durable broker, JSONL
  writer, evidence writer, or Chronicle writer consumes runtime events
- WHEN the adapter is introduced or migrated
- THEN it MUST consume canonical event envelopes or an explicitly documented lowering from those
  envelopes
- AND it MUST NOT define a second event-bus abstraction, own subject meaning, decide transition
  validity, decide proof closure, or promote raw provider events into Chronicle truth

#### Scenario: migration names the old dialect deletion target

- GIVEN a command, runner, policy gate, adapter, capability package, or agent-facing surface has a
  local event, logging, timing, JSONL, callback, or provider-stream dialect
- WHEN maintainers migrate it to the EventBus substrate
- THEN the change MUST name the subject owner, event names, payload contract, clock source,
  projection adapter if present, proof closure, and deletion target for the old dialect
- AND broad mechanical rewrites without a deletion target MUST NOT count as EventBus adoption

### Requirement: Dependency Tooling Refresh Preserves Python 3.12+ Readiness

Repository runtime readiness MUST keep dependency, lock, hook, npm, CI, pixi, and container version
surfaces on latest stable Python 3.12+ compatible releases or document a concrete resolver
exception.

#### Scenario: latest stable refresh uses repository authorities

- GIVEN maintainers refresh dependency and tooling versions for the repository
- WHEN a version surface is generated from repository dependency authorities
- THEN maintainers MUST update the authority first
- AND regenerate the generated requirement or lock projection through the repository command plane
- AND generated projections MUST NOT become independent dependency authorities

#### Scenario: resolver exceptions remain explicit

- GIVEN a direct or transitive upstream dependency prevents latest stable adoption under Python
  3.12+
- WHEN maintainers keep an upper bound, pinned version, or older stable release
- THEN the retained constraint MUST be backed by resolver evidence
- AND the constraint MUST remain scoped to the affected compatibility lane

#### Scenario: maintainer route verifies remote CI

- GIVEN the local upgrade task has passed local closeout
- WHEN maintainers publish the completed refresh
- THEN they MUST push `dev` and `master` through the maintainer route
- AND verify remote CI passes for the final pushed SHA on both refs

### Requirement: Runtime Readiness Specifications Stay Formatter-Stable

Runtime-readiness specifications MUST remain in repository Markdown formatter output form so full
closure profile runs do not leave repeated live-spec formatting drift in task or coordination
worktrees.

#### Scenario: full closure profile normalizes runtime-readiness spec structure

- GIVEN a live `runtime-readiness` OpenSpec specification participates in full closure profile
  validation
- WHEN maintainers repair profile-reported Markdown formatter drift
- THEN the affected runtime-readiness specification MUST be normalized with
  `di-effect docs format markdown`
- AND the resulting live spec edit MUST be represented by a matching `runtime-readiness` OpenSpec
  delta before local closeout

### Requirement: Accepted ADR Runtime Guidance Uses Canonical Decision Paths

Accepted ADR Python compatibility guidance MUST be checked through the active CI runtime policy when
it appears under either the canonical accepted decision ADR path or the historical accepted ADR
path.

#### Scenario: relocated accepted ADR compatibility guidance requires the Python authority

- GIVEN an accepted ADR exists under `docs/decisions/adr/accepted/`
- AND the ADR contains Python 3.12 compatibility guidance
- WHEN the CI runtime policy evaluates active runtime guidance surfaces
- THEN it MUST require that guidance to reference
  `.config/tooling/repo/python_portability_authority.toml`
- AND any issue MUST identify the relocated ADR path

#### Scenario: historical accepted ADR compatibility guidance remains governed

- GIVEN an accepted ADR exists under `docs/adr/accepted/`
- AND the ADR contains Python 3.12 compatibility guidance
- WHEN the CI runtime policy evaluates active runtime guidance surfaces
- THEN it MUST require that guidance to reference
  `.config/tooling/repo/python_portability_authority.toml`
- AND any issue MUST identify the historical ADR path

### Requirement: Agentic OpenSpec Runtime Supply Is Version-Governed

The repository MUST declare OpenSpec `1.6.0` in both the agentic Docker default and tracked tools
environment, and the agentic runtime readiness checker MUST reject either source when it does not
match the required version.

#### Scenario: Tracked agentic runtime supply is current

- GIVEN the agentic Dockerfile and tools environment example are present
- WHEN `di-effect repo check runtime agentic-toolchain` evaluates tracked runtime supply
- THEN the Docker default and `DI_EFFECT_AGENTIC_OPENSPEC_VERSION` MUST both equal `1.6.0`
- AND the check MUST report a version-specific issue when either value differs

### Requirement: Canonical Node Runtime Selection Has No Project Selector

The repository MUST not contain a root `.node-version` selector. Node 26 is the minimum project
runtime declared by LikeC4 root package and lock metadata, GitHub hosted CI setup steps, and the
GitLab bootstrap default. GitLab bootstrap anchors MUST remain version-neutral.

#### Scenario: Node 26 contract aligns package and CI projections without a selector

- GIVEN the repository has no root `.node-version` file
- WHEN runtime contract validation reads LikeC4 metadata and hosted CI surfaces
- THEN `tools/likec4/package.json` and its lock-root metadata MUST require `>=26`
- AND each GitHub setup step MUST explicitly select Node `26`
- AND the GitLab bootstrap default MUST be Node `26`
- AND the hosted GitLab template and generated `.gitlab-ci.yml` MUST use the same neutral Node
  bootstrap anchor
- AND no active Node 24-labelled selector, bootstrap anchor, or `.node-version` reference MAY remain
  in those surfaces

#### Scenario: Node 26 executes LikeC4 architecture generation

- GIVEN Homebrew supplies the global Node 26 execution owner
- AND the tracked LikeC4 runtime state is installed
- WHEN LikeC4 generates Mermaid from `tools/likec4/models`
- THEN the command MUST complete under Node 26
- AND it MUST produce Mermaid artifacts without changing tracked source files
