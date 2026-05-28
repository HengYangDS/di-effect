# Delta for Proof Lane Execution

---

## MODIFIED Requirements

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

- GIVEN \[`contracts.py`\][ref-1] runs inside `di-effect policy run --mode full`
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

- GIVEN \[`portability.py`\][ref-3] runs inside `di-effect policy run --mode full`
- WHEN the checker skips files that lack compat-policy text hints, derives import and attribute
  violations from one main tree walk, and resolves inline `-c` payloads only when source text can
  contain them
- THEN it MAY reuse those accelerators
- AND it MUST still evaluate every file in the configured compat-import surface and preserve the
  existing violation set

#### Scenario: full mode keeps tracked repo-root startup hooks inside compat-import scope

- GIVEN \[`portability.py`\][ref-4] runs inside `di-effect policy run --mode full`
- AND tracked repo-root startup hooks such as `repo_path_bootstrap.py`, `conftest.py`, or
  `sitecustomize.py` exist outside package source roots
- WHEN the checker resolves the compat-import surface through its configured extra paths
- THEN those startup hooks MUST remain inside the default compat-import scan scope
- AND the checker MUST preserve the same hint-gated analysis and existing violation behavior for
  that expanded surface

#### Scenario: full mode reuses cached MCP render-contract composition without narrowing scope

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/render_contract.py`
  ([implementation][ref-5]) runs inside `di-effect policy run --mode full`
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
  ([implementation][ref-6]) runs without explicit markdown paths and without `--all`
- WHEN the checker resolves its targets
- THEN it MUST scan only changed governed SSOT markdown files
- AND it MUST ignore changed non-SSOT paths outside that governed markdown surface

### Requirement: Changed-Test Proof Uses Structural Routing Before Fallback Scope

The repository MUST prefer exact mirrored tests and structural dependency targets before falling
back to coarse directory targets when `di-effect test changed` resolves impacted proof for changed
files.

#### Scenario: exact mirrored changed-tests entrypoint test suppresses generic fallback

- GIVEN \[`run.py`\][ref-7] changes
- AND the selector can resolve
  `tests/unit/di_effect_tooling/tests/changed/entrypoints/test_command_kernel.py` ([proof][ref-8])
- WHEN impacted tests are collected
- THEN the selector MUST include the exact mirrored test file
- AND it MUST NOT include the generic \[`tests/unit/di_effect_tooling/`\][ref-9] fallback directory
  for that path

#### Scenario: structural runtime dependents extend exact selection without reintroducing coarse scope

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/integration/runtime/suite.py`
  ([implementation][ref-10]) changes
- AND the selector can resolve `tests/unit/di_effect_tooling/repo/integration/runtime/test_suite.py`
  ([proof][ref-11])
- AND companion integration-runtime tests import that runtime surface directly
- WHEN impacted tests are collected
- THEN the selector MUST include both the exact mirrored test and the structural companion tests
- AND it MUST still suppress unrelated fallback directories for that path

#### Scenario: structural package-to-script dependency suppresses package-wide fallback

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity`
  `collaboration_hardening.py` ([implementation][ref-12]) changes
- AND `tests/unit/di_effect_tooling/repo/opportunity/test_command.py` ([proof][ref-13]) imports that
  package surface through the governed script consumer
- WHEN impacted tests are collected
- THEN the selector MUST include that structural dependent proof
- AND it MUST NOT fall back to the whole
  [`tests/unit/di_effect_tooling/`](../../../../../tests/unit/di_effect_tooling/) package directory
  for that path

### Requirement: Universal Gate Handoff Proof Routing Stays Surface-Specific

The repository MUST keep `handoff-recovery-contract` in the compiled universal gate scoped to
handoff-specific scripts and handoff report or artifact surfaces, and MUST keep those scopes aligned
with the agent-neutral handoff defaults.

#### Scenario: generic collaboration-runtime config does not select handoff proof

- GIVEN commit-stage universal-gate routing for
  \[`.config/tooling/control_plane/profiles/interactive.toml`\][ref-14]
- WHEN the plan is compiled
- THEN the path MAY still resolve to `collaboration-runtime`
- AND the plan MUST NOT include `handoff-recovery-contract`

#### Scenario: generic proof-fabric script does not select handoff proof

- GIVEN commit-stage universal-gate routing for
  `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli`
  `work_tracking/control_plane_lock.py` ([implementation][ref-15])
- WHEN the plan is compiled
- THEN the path MUST resolve to `proof-fabric`
- AND the plan MUST NOT include `handoff-recovery-contract`

#### Scenario: handoff-specific surfaces still select handoff proof

- GIVEN commit-stage universal-gate routing for
  `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/runtime`
  `handoff_recovery.py` ([implementation][ref-16])
- OR a path under `var/reports/agent_session_handoffs/`
- OR a path under `var/artifacts/handoffs/`
- WHEN the plan is compiled
- THEN the plan MUST include `handoff-recovery-contract`
- AND stale coordination-runtime roots such as `var/tools/control_plane/` MUST NOT define
  handoff-proof scope

### Requirement: Proof Checks Reuse Single-Pass File Inventories Without Narrowing Scope

Proof-lane checks MUST reuse one prepared repo-relative file inventory, one single-pass text scan,
or one archive snapshot across fast and full policy modes when the acceleration preserves the
existing candidate scope, allowed-file exemptions, and emitted finding set.

#### Scenario: config-layout literal checks reuse one Python-source inventory

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py`
  ([implementation][ref-20]) runs in a proof lane
- WHEN it validates runtime-env path literals and governed artifact path literals
- THEN it MUST scan each candidate Python file at most once per invocation for those literal
  families
- AND it MUST still enforce every literal-policy family against the same candidate set and
  allowed-file exemptions

#### Scenario: section-governance reuses normalized repo-relative candidates

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli` `sections.py`
  ([implementation][ref-21]) runs in changed-only or full-scan mode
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

[ref-1]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/import_boundary/contracts.py
[ref-10]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/integration/runtime/suite.py
[ref-11]: ../../../../../tests/unit/di_effect_tooling/repo/integration/runtime/test_suite.py
[ref-12]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/collaboration_hardening.py
[ref-13]: ../../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-14]: ../../../../../.config/tooling/control_plane/profiles/interactive.toml
[ref-15]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/control_plane_lock.py
[ref-16]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/runtime/handoff_recovery.py
[ref-20]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py
[ref-21]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py
[ref-3]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/imports/portability.py
[ref-4]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/imports/portability.py
[ref-5]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/render_contract.py
[ref-6]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-7]: ../../../../../packages/di-effect-tooling/src/di_effect_tooling/tests/changed/entrypoints/run.py
[ref-8]: ../../../../../tests/unit/di_effect_tooling/tests/changed/entrypoints/test_command_kernel.py
[ref-9]: ../../../../../tests/unit/di_effect_tooling/
