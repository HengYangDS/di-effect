# Proof Lane Execution Specification Delta

---

## ADDED Requirements

### Requirement: GitLab Linux Proof Lanes Bootstrap Required Base Tools On Slim Images

GitLab Linux proof lanes that start from slim Python base images MUST ensure the base tools needed
by repository proof steps exist before policy, hook, or external-tool download stages run.

#### Scenario: slim image jobs install missing base tools before gitleaks and policy checks

- GIVEN a GitLab proof-lane job starts from a slim Python container image
- AND the image is missing `git`, `curl`, or CA certificates
- WHEN the shared `before_script` initializes the job
- THEN it MUST install the missing tools through the available distro package manager
- AND later proof steps MUST be able to inspect git state and download external tools without
  assuming those binaries were preinstalled

#### Scenario: images that already contain the required tools avoid redundant bootstrap

- GIVEN a GitLab proof-lane job starts from an image that already provides `git`, `curl`, and CA
  certificates
- WHEN the shared `before_script` initializes the job
- THEN it MUST leave the base image unchanged
- AND the proof lane MUST continue directly to the Python dependency bootstrap

#### Scenario: MCP-sensitive policy diffs prewarm governed service evidence before policy gates

- GIVEN a hosted proof-lane policy job resolves a changed-only diff
- AND that diff touches `openspec/`, the governed `mcp-core` bridge/runtime surfaces, or
  YouTrack-governed work-tracking surfaces
- WHEN the job prepares to execute changed-only policy gates
- THEN it MUST install the runtime prerequisites needed by the repo-local governed MCP services
- AND it MUST run MCP smoke against the governed service set implied by that diff before invoking
  the policy gate entrypoint
- AND `mcp-core` diffs MUST prewarm `di-effect-agents`, `di-effect-runbook`,
  `di-effect-ssot`, and `openspec`
- AND OpenSpec-only diffs MUST prewarm at least `openspec`
- AND YouTrack-sensitive diffs MUST prewarm `youtrack` using the configured provider runtime env
- AND the policy lane MUST emit fresh invocation evidence for every required governed service for
  downstream proof checks

#### Scenario: hosted pre-commit and raw gitleaks scans stay within the CI diff scope

- GIVEN a hosted GitHub or GitLab proof-lane job runs pre-commit or raw gitleaks validation
- WHEN the job resolves the provider base/head refs for the current branch, merge request, or pull
  request
- THEN the pre-commit lane MUST build a changed-files manifest from that diff and use the scoped
  fast pre-commit entrypoint instead of a whole-repository run
- AND the raw gitleaks lane MUST scan only the resolved commit range, falling back to the current
  commit when the base ref is unavailable in the checkout
- AND the raw gitleaks lane MUST honor repository-approved `.gitleaksignore` fingerprints for
  assessed false positives in that scanned range
- AND hosted gitleaks binary bootstrap MUST download a complete release archive before extraction,
  retry transient transfer failures, and avoid piping a truncated stream directly into `tar`
- AND those lanes MUST NOT fail only because of unrelated whole-repository baseline debt outside
  the resolved diff scope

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

#### Scenario: compat lanes keep declared low-version toolchains executable

- GIVEN the proof lane validates the repository support floor across Python 3.6, 3.7, 3.8, and 3.9
- WHEN the compat lane installs generated dev requirements and imports runtime/config helpers
- THEN those requirements MUST resolve interpreter-compatible package versions for each supported
  lane
- AND low-version helper imports MUST avoid Python 3.6 syntax or runtime traps during bootstrap
- AND low-floor hook/shadow helpers that derive reusable temp roots or pycache prefixes MUST avoid
  direct `time.time_ns()` runtime calls and use version-compatible timestamp helpers instead
- AND typed collection helper modules MUST avoid evaluating `collections.abc` generic subscripts at
  import time on Python 3.6-3.8
- AND context helper modules MUST avoid evaluating `contextvars.ContextVar` generic subscripts at
  import time on Python 3.6-3.8
- AND low-floor CLI/runtime helpers MUST source compatibility-only typing symbols such as
  `TypedDict` from `typing_extensions` while Python 3.7 remains in scope
- AND scoped maintenance scripts MUST defer optional `pre_commit` imports until execution paths
  require them on compat lanes
- AND governed CLI completion generators MUST keep framework-surface imports policy-compliant while
  still resolving Click shell completion helpers on Python 3.6
- AND compat-sensitive report or handoff writers that force LF newlines MUST use file IO helpers
  that remain callable on Python 3.7-3.9 instead of relying on newer `Path.write_text(...)`
  keyword support
- AND package metadata updates required by compat fixes MUST preserve canonical `pyproject.toml`
  layout so hosted policy lanes continue after dependency changes
- AND optional-backend helpers MUST raise explicit import failures when a requested backend is
  unavailable so compat validation can prove fallback behavior deterministically
- AND governance or MCP smoke tests that require unsupported runtime dependencies on older lanes
  MUST skip explicitly instead of failing during test collection
- AND CI-sensitive tests that exercise hosted validator selection or repo-root fallbacks MUST
  control hosted-CI environment variables and temp-root assumptions explicitly so proof lanes fail
  only on real runtime regressions
- AND governed SSOT search helpers used by proof or smoke tooling MUST stay bounded enough that
  low-floor proof lanes do not time out only because they scan repository markdown content

#### Scenario: compat metadata remediations preserve canonical pyproject layout

- GIVEN a compat-lane remediation changes `packages/*/pyproject.toml` dependency declarations to
  keep supported Python proof lanes installable
- WHEN the hosted policy lane validates package metadata after that remediation
- THEN the changed package metadata MUST continue to satisfy the repository canonical pyproject
  layout and dependency-grouping contract
- AND the proof lane MUST NOT fail only because the compatibility fix left dependency entries in a
  non-canonical group ordering

#### Scenario: hosted changed-only policy keeps touched Python helpers formatter-clean

- GIVEN a runtime-convergence remediation changes governed Python helpers or their tests
- WHEN the hosted policy lane runs the changed-only strict profile for that remediation
- THEN every changed Python file in scope MUST satisfy the repository Ruff format contract
- AND the proof lane MUST NOT stop at formatter drift before validating the intended compat or
  runtime convergence behavior
- AND hosted Python 3.12 proof lanes MUST still select the dev lock bootstrap when the base image
  exports a patch-level `PYTHON_VERSION` value such as `3.12.11`

#### Scenario: hosted MCP smoke reports structured server failures instead of raw task-group noise

- GIVEN a hosted proof lane runs MCP smoke against one or more configured servers
- WHEN one server exits through a `SystemExit`-class validation or runtime boundary inside the async
  per-server smoke task
- THEN the smoke runner MUST convert that exit into a structured per-server failure result
- AND the emitted failure detail MUST surface the underlying server error instead of only
  `unhandled errors in a TaskGroup`

#### Scenario: hosted MCP smoke keeps tool-specific timeout budgets intact

- GIVEN a hosted proof lane runs MCP smoke against a configured server with a tool probe that
  passes `timeout_seconds`
- AND the declared tool timeout exceeds the default per-step smoke timeout
- WHEN the smoke runner wraps the MCP `call_tool` request and the surrounding per-server check
- THEN the outer smoke timeout budget MUST allow at least the declared tool timeout plus response
  and teardown grace
- AND the proof lane MUST NOT fail only because the smoke harness cancels a probe before its own
  declared timeout budget expires

#### Scenario: hosted YouTrack smoke allows trusted local HTTP bridge endpoints

- GIVEN a hosted proof lane runs the YouTrack MCP bridge against a trusted local runtime exposed
  through a non-`localhost` HTTP hostname such as `host.docker.internal`
- WHEN the generated `mcp-remote` command is rendered for that bridge
- THEN it MUST pass `--allow-http` so the local containerized runner can reach the trusted HTTP
  endpoint without requiring TLS
- AND smoke diagnostics MUST surface an explicit `--allow-http` remediation instead of only raw
  task-group noise if a non-local HTTP endpoint is rejected before initialization

#### Scenario: hosted changed-only policy generates handoff recovery artifacts before validation

- GIVEN a hosted changed-only policy run selects both `Generate handoff recovery contract` and
  `Check handoff recovery contract`
- AND the runner starts from a clean checkout that removes prior `var/` artifacts before policy
  execution
- WHEN the policy runner groups read-only validation steps for batched execution
- THEN it MUST keep the handoff recovery contract generation step in an earlier execution position
  than the dependent validation step
- AND the validation step MUST read the freshly generated contract from the current checkout
- AND the lane MUST NOT fail only because the dependent check ran before the generator recreated the
  artifact
