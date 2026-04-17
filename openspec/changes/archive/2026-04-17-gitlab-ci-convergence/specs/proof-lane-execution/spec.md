# Delta for proof-lane-execution

---

## ADDED Requirements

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
