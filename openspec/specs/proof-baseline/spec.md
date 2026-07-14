# Proof Baseline Specification

---

## Purpose

Baseline proof requirements such as tests, lint, builds, and coverage.

---

## Requirements

### Requirement: Test Coverage Threshold

The test suite MUST maintain a minimum coverage percentage as defined in
[`pyproject.toml`](../../../pyproject.toml) `[tool.coverage.report] fail_under`.

#### Scenario: Coverage regression

- GIVEN the current coverage is at or above the threshold
- WHEN a pull request reduces coverage below the threshold
- THEN the CI pipeline MUST fail

### Requirement: Pre-commit Gate

All committed files MUST pass the pre-commit hook chain before being accepted.

#### Scenario: Format violation

- GIVEN a Python file with trailing whitespace
- WHEN the developer runs `git commit`
- THEN the pre-commit hook rejects the commit
- AND the violation is reported with file and line number

#### Scenario: strict prose changed files run before push

- GIVEN a staged Markdown file under `docs`, `rules`, `examples`, `openspec/changes`, or root
  `README.md`
- WHEN the default or full pre-commit lane runs
- THEN it MUST run the strict Vale rule set through `di-effect repo check quality strict-audits`
- AND it MUST use the configured strict Vale scope and config from the strict audit SSOT
- AND it MUST reject deterministic prose violations before the change reaches pre-push

### Requirement: Documentation Build

The Sphinx documentation site MUST build without errors.

#### Scenario: Broken cross-reference

- GIVEN a documentation file with an invalid internal link
- WHEN `sphinx-build` runs with `-W` (warnings as errors)
- THEN the build fails with a clear error message

### Requirement: Policy-Governed Helper Docstrings Stay Pydoclint-Compliant

Private helper functions in repository-governed modules MUST satisfy the active pydoclint contract
when those modules are covered by policy lanes.

#### Scenario: Helper docstring misses required sections

- GIVEN a governed helper function without the required `Args` or `Returns` sections
- WHEN pydoclint runs in the policy lane
- THEN the violation MUST be reported
- AND the change MUST not be considered quality-complete until the docstring matches the lint
  contract

#### Scenario: Documentation-only compliance fix preserves behavior

- GIVEN a change that updates helper docstrings to satisfy pydoclint
- WHEN the runtime or unit tests execute after the edit
- THEN behavior MUST remain unchanged
- AND the quality lane passes without introducing new docstring violations

### Requirement: Artifact Path Defaults Use Shared Repository Contracts

Governed autonomy and opportunity workflows MUST use shared artifact-path defaults instead of ad hoc
tracked literals.

#### Scenario: Policy inspects a migrated script

- GIVEN a script covered by the artifact-path defaults policy
- WHEN the policy gate scans its tracked defaults
- THEN the script MUST resolve artifact paths through the shared defaults contract
- AND tracked `var/artifacts/...` literals are reported as violations

#### Scenario: Config-layout covers OpenSpec artifact defaults

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py`
  ([implementation][implementation-artifact-layout-python]) scans tracked Python sources for
  governed artifact-path literals
- WHEN a non-default module hard-codes an OpenSpec path under `var/artifacts/openspec/`
- THEN the policy MUST report the literal as a violation
- AND `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py`
  ([contract][contract-artifact-defaults-python]) MUST remain exempt

#### Scenario: Config-layout covers collaboration artifact defaults

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py`
  ([implementation][implementation-artifact-layout-text]) scans tracked Python sources for governed
  artifact-path literals
- WHEN a non-default module hard-codes handoff, agentic, compliance, or maintenance artifact paths
- THEN the policy MUST report each literal family as a violation
- AND `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py`
  ([contract][contract-artifact-defaults-text]) MUST remain exempt

### Requirement: Empty Tracked Baselines Retire Instead Of Persisting As Shell Files

The repository MUST retire tracked proof baseline artifacts and baseline-only governance surfaces
once the tracked baseline payload reaches zero live entries.

#### Scenario: tracked doc-format baseline reaches zero issues

- GIVEN the repository no longer carries a tracked `doc_format` baseline file for known formatting
  debt
- WHEN proof-baseline policy surfaces are refreshed
- THEN the default `doc_format` policy MUST stop advertising a baseline path just to preserve a zero
  shell
- AND doc-format checks without an explicit baseline path MUST treat the baseline set as empty
- AND explicit custom baseline paths MUST remain supported and MUST fail fast when the path is
  missing

### Requirement: Empty Exception Shells Retire Instead Of Persisting As Waiver Placeholders

The repository MUST retire tracked exception registries and exemption shell files once they no
longer carry active waiver entries.

#### Scenario: format exception registry carries zero active txt exceptions

- GIVEN \[`.config/tooling/repo/format_selection.toml`\][config-format-selection] defines no
  explicit tracked `.txt` file exceptions
- WHEN proof-baseline policy artifacts are refreshed
- THEN the tracked `format_exceptions.toml` registry and its sidecar metadata MUST be removed
- AND a missing default format exception registry MUST mean no active format exceptions

#### Scenario: section governance exception registry carries zero active waivers

- GIVEN section-governance policy carries no active `[[exceptions]]` waivers
- WHEN section-governance policy surfaces are refreshed
- THEN the tracked `section_governance_exceptions.toml` registry and its sidecar metadata MUST be
  removed
- AND a missing default section-governance exception registry MUST mean no active waivers

#### Scenario: doc-size path exemption list carries zero live paths

- GIVEN the tracked doc-size path exemption list contains no live exemption paths
- WHEN documentation size governance artifacts are refreshed
- THEN the tracked `docs/.size_exemptions.txt` shell file MUST be removed
- AND doc-size checks without that file MUST treat path exemptions as an empty set

### Requirement: Proof Lanes Reject Generic Compatibility Exception Residue

Proof-baseline governance MUST reject retired generic compatibility-exception machinery so the
repository keeps exactly one approved compatibility boundary: `Python 3.12+`.

#### Scenario: retired compatibility-surface table survives in policy

- GIVEN semantic identifier review policy still declares a `[compatibility_surface]` table
- WHEN proof-baseline governance loads that policy
- THEN the run MUST fail before downstream identifier scans continue
- AND maintainers MUST delete the retired table instead of preserving sunset windows or shim budgets

#### Scenario: module review row keeps retired shim metadata

- GIVEN a semantic identifier review module row still carries `canonical_import`, `owner`, `sunset`,
  `notice_path`, `change_slug`, or `allowed_deprecated_import_paths`
- WHEN proof-baseline governance loads that policy
- THEN the run MUST fail
- AND maintainers MUST keep only canonical modules plus direct caller migration, not per-path
  compatibility exceptions

### Requirement: Proof Lanes Retire Recurring Hygiene Residue

Tracked files touched by proof-baseline hooks MUST be stored in their canonical encoding,
formatting, docstring, and markdown-spacing state so repeated proof runs do not create avoidable
workspace drift.

#### Scenario: source gate rejects explicit non-canonical JSON escaping

- GIVEN a Python source under `packages/` participates in proof-governed artifact generation,
  refresh, or policy enforcement
- WHEN the source passes explicit `ensure_ascii=False` to a JSON renderer
- THEN proof-baseline governance MUST fail the source before commit or policy execution
- AND maintainers MUST reuse canonical JSON escaping instead of relying on hook rewrites

### Requirement: Quality Inventory Coverage Resolves Through Canonical Proof Entry Points

The quality tooling inventory MUST converge to zero uncovered scripts by modeling coverage through
canonical proof and operator entry surfaces, including policy steps, tracked justfile entrypoints,
tracked CI template commands, the runbook registry CLI inventory block, and compatibility wrappers
that delegate to already-covered proof or operator lanes. The rendered proof projection MUST remain
generated by the canonical quality-inventory CLI and MUST stay synchronized before publication.

#### Scenario: principle governance checks are published through tracked proof lanes

- GIVEN `system/routing.toml` publishes `principle-registry-validate` and
  `principle-coverage-validate`
- AND `di_effect_tooling.repo.policy.step_catalog` publishes the same check entrypoints in the
  policy inventory surface
- WHEN `di-effect repo quality-inventory generate` rebuilds the inventory
- THEN both principle-governance checks MUST count as covered proof entrypoints
- AND the inventory MUST NOT treat those tracked entrypoints as uncovered script debt

#### Scenario: hosted smoke wrapper is published through tracked CI templates

- GIVEN tracked GitHub Actions and GitLab CI template sources execute
  `di-effect workspace mcp smoke`
- WHEN quality inventory generation resolves direct script coverage
- THEN `packages/di-effect-tooling/src/di_effect_tooling/mcp/cli/commands/smoke.py` MUST count as
  covered
- AND the inventory MUST NOT report the wrapper as uncovered run debt

#### Scenario: operator recovery wrapper is published through runbook CLI inventory

- GIVEN the tracked runbook registry CLI inventory publishes
  `di-effect repo workspace recover-ide-shelf`
- WHEN quality inventory generation resolves direct script coverage
- THEN `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/recover_ide_shelf.py`
  MUST count as covered
- AND the inventory MUST NOT require a separate uncovered allowlist entry for that operator surface

#### Scenario: arbitrary prose mentions do not count as coverage

#### Scenario: full quality inventory projection stays synchronized before publication

- GIVEN command-plane, policy-catalog, proof-lane, or runbook changes alter the covered quality
  surface graph
- WHEN full policy validates generated proof inventory projections before protected branch
  publication
- THEN `docs/_generated/quality_tooling_inventory.md` MUST match the output of
  `di-effect repo quality-inventory generate`
- AND the sidecar inventory artifact MUST match the same generation run
- AND protected branch publication MUST fail until the tracked quality inventory projection is
  synchronized

#### Scenario: protected publication requires current quality tooling projection

- GIVEN command-plane, policy-catalog, proof-lane, or runbook changes alter the covered quality
  surface graph
- WHEN protected branch pre-push validates generated quality inventory projections
- THEN `docs/_generated/quality_tooling_inventory.md` MUST match the output of
  `di-effect repo quality-inventory generate`
- AND the sidecar inventory artifact MUST match the same generation run
- AND protected branch publication MUST fail until the tracked quality inventory projection is
  synchronized

#### Scenario: full closure profile projection drift is repaired before closeout

- GIVEN `di-effect policy run --profile kernel-convergence-closure` reports tracked quality
  inventory drift or Markdown formatter drift on live proof surfaces
- WHEN maintainers repair the drift for local task closeout
- THEN the tracked quality inventory projection MUST be regenerated with
  `di-effect repo quality-inventory generate`
- AND affected Markdown proof surfaces MUST be normalized with `di-effect docs format markdown`
- AND the primary coordination checkout MUST NOT retain generated proof drift after the task branch
  has closed out

### Requirement: Module Layout Proof Gate Hardens Touched Namespace Families

The module-layout proof gate MUST expand touched governed library namespace families and fail
sibling prefix-family layouts instead of letting partial edits continue one file at a time.

#### Scenario: targeted scan touches one file in a governed namespace family

- GIVEN a changed-only or explicit-target module-layout scan includes one file from a governed
  library namespace family that the module-layout policy recognizes
- WHEN the proof gate resolves the effective target set
- THEN the gate MUST expand the scope to the full touched family before evaluation
- AND the gate MUST emit one failure explaining that the concept must move to `<concept>/` with a
  boundary-only `__init__.py`

#### Scenario: untouched historical family stays outside the targeted ratchet

- GIVEN the repository still contains a historical governed namespace family that is not part of the
  current changed or explicit target set
- WHEN the proof lane runs in targeted scope
- THEN the gate MUST not fail unrelated untouched families
- AND the ratchet MUST activate as soon as any file from that family enters the targeted scope
- GIVEN a `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/` entrypoint is
  mentioned only in prose outside tracked CI template sources and the runbook CLI inventory block
- WHEN quality inventory generation resolves direct script coverage
- THEN that prose mention alone MUST NOT count as coverage
- AND maintainers MUST publish the command through one canonical tracked surface before the script
  is considered covered

### Requirement: Quality Inventory And Advisory Proof Surfaces Reuse Canonical Tooling Runtimes

Quality inventory generation and advisory proof surfaces MUST reuse canonical package-owned tooling
runtimes for external tool catalogs, script coverage, and rendered inventory output.

#### Scenario: principle backend coverage uses canonical evidence and central exceptions

- GIVEN a principle declares mature-tool backends in `.config/tooling/repo/meta/principles.toml`
- AND `system/exceptions.toml` carries an active exception with matching `tool_backend_ids`
- WHEN quality inventory generation or `check_quality_tooling_inventory` evaluates backend coverage
- THEN observed runners MUST normalize to canonical backend IDs
- AND tracked repo-path evidence MAY classify a backend as `adapted`
- AND an active matching central exception MAY classify a backend as `excepted` rather than
  `missing`
- AND missing backend IDs without a matching active exception MUST still fail the proof surface

#### Scenario: rendered quality inventory exposes principle backend coverage

- GIVEN principle backend coverage has been computed from canonical backend evidence
- WHEN quality inventory Markdown or governance scorecard projections are rendered
- THEN they MUST include principle backend counts and missing backend IDs
- AND they MUST report per-principle coverage through covered, excepted, partial, or missing status
  rather than collapsing all backend gaps into one undifferentiated metric

### Requirement: Proof Lanes Use Mature Dependency Hygiene Backends

Governed package changes MUST prove that runtime imports align with declared dependency ownership
through one canonical mature-tool backend before merge.

#### Scenario: canonical deptry runner fails governed dependency drift

- GIVEN a governed package under `packages/*` changes Python sources, package dependency
  declarations, or the tracked deptry policy
- WHEN the repository executes the canonical deptry runner in pre-commit or policy lanes
- THEN proof-baseline governance MUST fail `DEP001`, `DEP003`, and `DEP004` findings for the
  affected package set
- AND bounded repository-specific waivers MUST come only from the tracked deptry policy surface
- AND deptry MUST be published as active backend evidence rather than remaining under a central
  tool-first exception

### Requirement: Proof Gates Derive Compat Provider Dependency Ownership From Canonical Authority Policy

Repo-local proof gates MUST derive raw compat-provider dependency ownership from the tracked
compatibility-authority policy instead of maintaining standalone per-package forbidden-dependency
lists.

#### Scenario: policy lane fails a non-owner package that redeclares a raw compat provider

- GIVEN the tracked compatibility-authority policy assigns one raw provider dependency to a
  canonical authority owner package
- WHEN another governed package declares that raw provider dependency in `pyproject.toml` or an
  equivalent tracked dependency manifest
- THEN the proof gate MUST fail the package metadata
- AND the failure MUST identify the raw dependency and its canonical authority owner
- AND the owning package itself MAY continue to declare the raw provider dependency

### Requirement: Config-Layout Artifact Default Governance Keeps Regression Coverage

The proof baseline MUST keep targeted regression coverage for the live config-layout artifact
default policies that govern OpenSpec and collaboration artifact families.

#### Scenario: targeted proof covers governed OpenSpec and collaboration artifact families

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py`
  ([implementation][implementation-artifact-layout-governance]) governs OpenSpec, handoff, agentic,
  compliance, and maintenance artifact literals through shared defaults modules
- WHEN the targeted config-layout proof suite runs
- THEN the suite MUST assert literal violations for non-default modules in each governed artifact
  family
- AND the suite MUST exempt
  `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py`
  ([contract][contract-artifact-defaults-retained])
- AND the suite MUST exempt
  `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py`
  ([contract][contract-artifact-defaults-absolute])

### Requirement: Proof Gates Reject Public/Private Alias Shims

Repository Python sources MUST define canonical shared names directly instead of disguising private
implementations behind public alias shells or disguising public owner namespaces behind fake-private
local rebinding shells.

#### Scenario: policy lanes fail private symbols disguised as public names

- GIVEN a repository Python source introduces `public = _public`, `public: T = _public`, a top-level
  alias such as `public = _impl` or `_private = PUBLIC`, top-level alias that imports `_private` or
  `pkg._private` as a public local name, or a top-level alias that imports `public` or `pkg.public`
  as a fake-private local name, or a top-level alias that binds `public_module.attr` or
  `pkg.public_module.attr` into a fake-private local name
- WHEN pre-commit or policy proof gates evaluate governed Python files
- THEN proof-baseline governance MUST fail the source before merge
- AND dunder modules such as `__main__` MUST not be treated as private-name violations by this rule
- AND bounded `Python 3.12+` compatibility routing, when required, MUST stay inside the dedicated
  compatibility boundary rather than introducing same-name public/private alias shims

### Requirement: Proof Gates Reject Redundant Compatibility Authority Wrappers

Repo-local proof gates MUST fail redundant shared passthrough wrappers around tracked compatibility
capability authorities, MUST fail stale wrapper allowlist entries, and MUST reject wrapper exception
entries that are anonymous or past review.

#### Scenario: proof lanes fail a redundant compatibility wrapper

- GIVEN a governed Python source defines a function whose body only forwards parameters unchanged to
  a tracked canonical compatibility authority
- WHEN pre-commit or policy proof gates evaluate the source
- THEN the proof baseline MUST fail the wrapper
- AND the failure MUST identify the wrapper function and canonical target

#### Scenario: stale wrapper allowlist residue fails locally

- GIVEN the tracked compatibility-authority policy still carries one wrapper allowlist entry
- AND the corresponding wrapper no longer exists in the governed scan roots
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the stale allowlist entry
- AND maintainers MUST remove the dead exception instead of preserving it as residue

#### Scenario: wrapper exception governance metadata is missing or stale

- GIVEN the tracked compatibility-authority policy carries a wrapper exception entry without owner,
  reason, or review expiry metadata, or with an expiry inside the configured review window
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the policy load
- AND maintainers MUST renew or retire the exception before merge

### Requirement: Proof Gates Reject Cross-Module Execution-Surface Private Access

Repo-local proof gates MUST fail cross-module imports of private execution surfaces outside the
tracked policy exceptions, MUST fail stale private-access allowlist entries, and MUST reject
exception entries that are anonymous or past review.

#### Scenario: stale private-access allowlist residue fails locally

- GIVEN the tracked execution-surface-private-access policy still carries one allowlist pair
- AND the corresponding private import no longer occurs in the governed scan roots
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the stale allowlist pair
- AND maintainers MUST remove the dead exception instead of preserving it as residue

#### Scenario: private-access exception governance metadata is missing or stale

- GIVEN the tracked execution-surface-private-access policy carries one exception entry without
  owner, reason, or review expiry metadata, or with an expiry inside the configured review window
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the policy load
- AND maintainers MUST renew or retire the exception before merge

### Requirement: Proof Gates Reject Path-Resolution Passthrough Wrappers

Repo-local proof gates MUST fail redundant path-resolution passthrough wrappers outside the tracked
policy exceptions, MUST fail stale wrapper allowlist entries, and MUST reject exception entries that
are anonymous or past review.

#### Scenario: proof lanes fail a redundant path-resolution wrapper

- GIVEN a governed Python source defines a function whose body only forwards parameters unchanged to
  a tracked canonical path resolver helper
- WHEN the proof gate evaluates the source
- THEN the proof baseline MUST fail the wrapper
- AND the failure MUST identify the wrapper function and canonical resolver helper

#### Scenario: stale path-resolution wrapper allowlist residue fails locally

- GIVEN the tracked path-resolution-wrapper policy still carries one wrapper allowlist entry
- AND the corresponding wrapper no longer exists in the governed scan roots
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the stale allowlist entry
- AND maintainers MUST remove the dead exception instead of preserving it as residue

#### Scenario: path-resolution wrapper exception governance metadata is missing or stale

- GIVEN the tracked path-resolution-wrapper policy carries one exception entry without owner,
  reason, or review expiry metadata, or with an expiry inside the configured review window
- WHEN the proof gate evaluates the repository
- THEN the proof baseline MUST fail the policy load
- AND maintainers MUST renew or retire the exception before merge

### Requirement: Python Runtime Import Governance Rejects Compatibility Wrappers

Repo-local Python runtime proof gates MUST reject removed compatibility namespaces and MUST allow
Python 3.12 stdlib APIs and explicitly declared third-party dependencies to be imported directly by
their owning packages.

#### Scenario: removed compatibility imports fail

- GIVEN a governed Python source imports a removed compatibility namespace or any submodule below it
- WHEN the portability import proof gate evaluates governed Python sources
- THEN the proof baseline MUST fail that source
- AND the guidance MUST direct maintainers to Python 3.12 stdlib APIs or canonical package modules

#### Scenario: direct dependency ownership replaces wrapper ownership

- GIVEN a package imports `attrs` or another third-party runtime directly
- WHEN package dependency proof evaluates package metadata
- THEN that package MUST declare the dependency directly
- AND no Python runtime wrapper package MAY own the dependency on its behalf

#### Scenario: typing backport imports fail closed

- GIVEN a governed Python source imports a typing backport module for a surface available from the
  active stdlib floor
- WHEN the portability import proof gate evaluates governed Python sources
- THEN the proof baseline MUST fail that source
- AND declaring a matching backport dependency MUST NOT make the import acceptable
- AND future typing-backport use MUST require a new governed policy contract before active code may
  import it

#### Scenario: portability import gate uses current epoch naming

- GIVEN policy automation routes the active Python import proof gate
- WHEN step labels, cache environment variables, and target-scope helpers are evaluated
- THEN they MUST use portability-import naming
- AND they MUST NOT expose active `compat_import` or `DI_EFFECT_COMPAT_IMPORTS_CACHE` surfaces

#### Scenario: portability import gate has no typing-backport dependency lane

- GIVEN a governed Python source imports a typing backport module for a surface available from the
  active stdlib floor
- WHEN the portability import proof gate scans source, renders failures, or computes cache state
- THEN the proof MUST treat the source as a direct import violation
- AND declaring or removing a package backport dependency MUST NOT affect portability-import
  acceptance, reporting, fingerprints, or preflight repo-state scope

### Requirement: RepoOS Proof Rejects Authority Shadowing

The RepoOS compiled-view proof MUST fail when repo-meta authority contracts introduce a second
canonical owner surface or blur the boundary between owner, realization, and derived projection
paths.

#### Scenario: duplicate canonical owner surface fails RepoOS proof

- GIVEN the tracked authority contract registry assigns the same `owner_path` to more than one
  governed subject
- WHEN `di-effect repo ontology generate --check` evaluates RepoOS
- THEN the proof MUST fail
- AND the failure MUST identify the duplicated owner surface

#### Scenario: derived path shadowing an owner surface fails RepoOS proof

- GIVEN one governed subject lists a path under `derived_paths`
- AND another governed subject uses that same path as `owner_path`
- WHEN the RepoOS compiled-view proof runs
- THEN the proof MUST fail
- AND maintainers MUST converge the path back to either owner or derived status before merge

### Requirement: Strict Ruff Baseline Refresh Uses The Canonical Audit Surface

The repository MUST converge tracked strict Ruff baseline drift through the canonical strict-audit
refresh surface and MUST keep the strict audit lane green after the refreshed baseline is written.

#### Scenario: strict Ruff refresh updates only the live baseline payload

- GIVEN the strict audit lane reports drift for `rules/lint/baselines/ruff-strict-baseline.json`
- WHEN a maintainer runs `di-effect repo check quality strict-audits --refresh-baselines`
- THEN the tracked strict Ruff baseline MUST be rewritten from the live strict audit result
- AND unrelated strict baseline artifacts MUST remain unchanged when their live payloads do not
  change

#### Scenario: refreshed strict audit lane verifies cleanly

- GIVEN the strict Ruff baseline has been refreshed through the canonical audit command
- WHEN `di-effect repo check quality strict-audits` reruns
- THEN the strict audit lane MUST pass
- AND maintainers MUST NOT need unrelated repository-wide style cleanup just to close the baseline
  refresh

### Requirement: Kernel Convergence Slices Use Blocking Changed-Scope Proof

Kernel convergence slices MUST run changed-scope and closeout blocking proof for encoding, markdown,
package deployment, package metadata, strict Python quality, and governed residue before broader
structural folding continues.

#### Scenario: changed-scope residue fails before the slice expands

- GIVEN a selected kernel-convergence slice touches governed encoding, markdown, deployment, or
  package-metadata surfaces
- WHEN the slice proof closure runs
- THEN those changed-scope checks MUST fail the slice before broader convergence continues
- AND maintainers MUST resolve the residue instead of postponing it to a later mixed batch

#### Scenario: structural package fold waits for supporting proof surfaces

- GIVEN a package-convergence slice depends on package metadata, deployment, or residue checks
- WHEN those supporting proof surfaces are not yet green for the changed scope
- THEN the structural fold MUST stop
- AND the supporting proof surfaces MUST be repaired before the fold is treated as ready

#### Scenario: strict Python modernization blocks convergence closeout

- GIVEN a kernel-convergence slice touches governed Python code
- AND the strict Ruff lane reports a Python 3.12-safe modernization residual such as `UP032`
- WHEN `di-effect policy run --profile kernel-convergence-closure` runs
- THEN the closure proof MUST fail before the batch is considered converged
- AND maintainers MUST apply the canonical Python modernization before retrying closure

### Requirement: Module-Layout Governance Preserves Bootstrap Fidelity And Owner Boundaries

The module-layout governance toolchain MUST treat sanctioned Python bootstrap preambles as governed
setup rather than generic structure debt, MUST keep module-layout-governed Python files owned by
module-layout normalization, and MUST route proof-shared test fixture modules through a dedicated
support context that enforces public/private section placement.

#### Scenario: sanctioned wrapper bootstrap does not count as arbitrary import-order debt

- GIVEN a governed Python wrapper uses tracked bootstrap setup before importing repo-local runtime
  modules
- WHEN the module-layout proof gate evaluates import ordering or divider-required structure
- THEN sanctioned bootstrap bindings and bootstrap control flow MUST not count as generic non-import
  content sections
- AND the proof gate MUST continue to fail unrelated top-level logic that is not part of the
  sanctioned bootstrap pattern

#### Scenario: tests conftest keeps pytest-plugin bootstrap ownership

- GIVEN `tests/conftest.py` performs tracked repo bootstrap before loading pytest hook helpers
- WHEN module-layout proof evaluates that file
- THEN the file MUST resolve through the dedicated `pytest_plugin` context rather than the generic
  test or entrypoint contexts
- AND only schema-declared bootstrap calls for that file MAY execute at import time

#### Scenario: underscore test helpers use proof-shared fixture ownership

- GIVEN a governed Python file matches `tests/_*.py` or `tests/**/_*.py`
- WHEN module-layout proof resolves that file
- THEN the file MUST resolve through the dedicated `test_fixture` context rather than the generic
  `test` context
- AND public shared helper functions or classes MUST live in `Public API`
- AND `Private Helpers` MUST remain private-only for that file

#### Scenario: test package boundaries outrank underscore fixture targeting

- GIVEN a governed Python file matches `tests/**/__init__.py`
- WHEN module-layout proof resolves that file
- THEN the file MUST resolve through `package_boundary`
- AND underscore fixture targeting MUST NOT turn package boundaries into executable test fixture
  modules

#### Scenario: test-fixture rebuilds remain formatter-stable

- GIVEN a governed test-fixture module has formatter-owned import groups or adjacent top-level
  public helpers
- WHEN module-layout normalization scaffolds or rebuilds that file from AST structure
- THEN the rendered output MUST preserve formatter-stable import group gaps
- AND top-level definitions MUST keep formatter-stable spacing
- AND a subsequent module-layout rebuild dry run MUST report no canonical text drift

#### Scenario: module-layout policy changes force full layout proof

- GIVEN a changed-only policy run includes a module-layout schema or module-layout tooling change
- WHEN policy step context builds layout commands
- THEN module-layout proof MUST run with full-scan semantics
- AND governed-python and python-blank-lines layout checks MUST also run without changed-only
  scoping

#### Scenario: package-owned CLI modules do not inherit library helper semantics

- GIVEN a governed package-owned command module lives under `packages/**/repo/**/cli/**`
- WHEN module-layout proof evaluates a path that matches the tracked command-surface target set
- THEN the file MUST resolve through the dedicated `package_cli` context rather than the generic
  library context
- AND entrypoint-style CLI/Main/Entrypoint section rules MUST still apply for that context
- AND tracked library-like exceptions in the same tree MAY remain on the library path

#### Scenario: section scaffolding does not inject generic blocks into governed Python modules

- GIVEN

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/scaffold/section_headers.py
  ```

  is asked to process a Python file already governed by module-layout policy

- WHEN the tool dispatches normalization ownership
- THEN it MUST route that file to module-layout normalization instead of generic section-governance
  bootstrap section injection
- AND non-module-layout text files MAY still use the generic section-governance path

#### Scenario: normalization scaffolding honors path-specific bootstrap allowances

- GIVEN a governed Python file matches tracked `top_level_call_exceptions` for module-layout policy
- WHEN module-layout normalization scaffolds or rebuilds that file from AST structure
- THEN path-declared bootstrap calls MUST stay in the canonical `Bootstrap` section
- AND those calls MUST NOT be downgraded into generic `Types and Constants` or `Config` sections

#### Scenario: tests conftest isolates ambient repo-root authority

- GIVEN hosted or local CI exports `DI_EFFECT_REPO_ROOT` for repository command execution
- WHEN pytest unit tests construct temporary repository roots
- THEN the shared pytest configuration MUST clear ambient `DI_EFFECT_REPO_ROOT` before each test
- AND tests that need a declared repository root MUST set it explicitly within that test

### Requirement: Module Namespace Imports Use Concrete Module Paths

Proof lanes MUST reject imports that bind a module namespace by importing the submodule through its
parent package, including in tests and repository-governed support code.

#### Scenario: test binds a private module namespace

- GIVEN a test needs to patch or call a concrete module namespace
- WHEN the test imports that namespace
- THEN it MUST use `import package.subpackage.module as local_name`
- AND it MUST NOT use `from package.subpackage import module as local_name`
- AND symbol imports MAY continue to use `from package.module import Symbol`

#### Scenario: policy contract tests bind concrete module namespaces directly

- GIVEN a policy contract test needs to patch or call helper functions on a concrete module
  namespace
- WHEN the test imports that module namespace
- THEN it MUST use `import package.subpackage.module as local_name`
- AND it MUST NOT use `from package.subpackage import module as local_name`

### Requirement: Module-Layout Name Shape Rejects Suffix-Heavy Library Stems

The module-layout proof gate MUST use tracked name-shape policy to reject governed library modules
whose flat stems exceed configured suffix-chain limits.

#### Scenario: targeted library module exceeds name-shape limits

- GIVEN the module-layout schema enables `name_shape` for `library` context
- AND a changed-only or explicit-target module-layout scan includes a governed library module whose
  stem exceeds the configured token or character limit
- WHEN module-layout proof evaluates that file
- THEN the proof MUST report the module name as suffix-heavy
- AND the message MUST direct maintainers toward a semantic subpackage, owner slice, or role
  membrane

#### Scenario: full scans respect targeted-only policy

- GIVEN the module-layout schema sets `name_shape.targeted_only = true`
- WHEN module-layout proof performs a full scan
- THEN suffix-heavy name-shape findings MUST NOT be emitted solely because historical untouched
  modules exist

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying removed
runtime parser or annotation compatibility paths in active policy helpers.

#### Scenario: default Python quality rejects retired typing annotation syntax

- GIVEN the repository runtime floor is Python 3.12
- AND a governed active Python source file uses annotation-only `typing.List`, `typing.Dict`,
  `typing.Tuple`, `typing.Set`, `typing.Optional`, `typing.Union`, or `# type:` comments where a
  native annotation can express the type
- WHEN the default Ruff lint lane runs for that file
- THEN the lane MUST require Python 3.12-native annotation syntax
- AND the source MUST be quality-complete only after the retired annotation form is replaced

#### Scenario: root bootstrap surfaces use the same Python-native syntax gate

- GIVEN the repository runtime floor is Python 3.12
- AND a governed root-level Python bootstrap surface such as pytest configuration, interpreter
  startup code, or repo path bootstrap code is loaded by local or push policy
- WHEN the default or strict Ruff lint lane evaluates that surface
- THEN it MUST apply the same Python 3.12-native typing modernization requirements as package, hook,
  test, and tool modules

#### Scenario: Python 3.12-safe modernization remains enforced

- GIVEN a Python source file uses `.format(...)` where Ruff can produce a Python 3.12-safe f-string
- WHEN `di-effect repo check quality strict-audits --mode ruff` runs
- THEN the strict Ruff lane MUST report the `UP032` violation
- AND the source MUST be quality-complete only after the f-string rewrite is applied

#### Scenario: subprocess rewrites are active under the Python 3.12 epoch

- GIVEN a Python source file uses `subprocess.run` with `universal_newlines=True`,
  `stdout=subprocess.PIPE`, or `stderr=subprocess.PIPE`
- WHEN `di-effect repo check quality strict-audits --mode ruff` runs
- THEN the strict Ruff lane MUST require the Python 3.12-safe modernization when Ruff can apply it
- AND runtime-floor readiness MUST be proven by `di-effect repo epoch python312-readiness`

#### Scenario: redundant UTF-8 encode defaults stay rejected

- GIVEN a governed Python source file calls `str.encode("utf-8")` or `str.encode(encoding="utf-8")`
  where Python's default encoding already applies
- WHEN the strict Ruff lane runs in the repository proof baseline
- THEN the lane MUST report the `UP012` modernization requirement
- AND the source MUST be quality-complete only after the redundant default encoding argument is
  removed without changing behavior

#### Scenario: root bootstrap strict profiles require annotation completeness

- GIVEN the repository runtime floor is Python 3.12
- AND root pytest configuration or repo path bootstrap code participates in local or protected
  branch publication proof
- WHEN the strict Ruff audit evaluates those surfaces
- THEN it MUST report missing public or private function annotations before remote publication
- AND the repair MUST add precise annotations or explicit dynamic boundaries rather than exception
  budgets or skipped strict-audit lanes

#### Scenario: strict Ruff audit uses the canonical Ruff wrapper

- GIVEN the strict Ruff audit runs as a proof-baseline gate
- WHEN it constructs the Ruff command
- THEN the audit MUST invoke the repository-owned Ruff quality wrapper rather than a bare `ruff`
  executable
- AND strict Ruff proof MUST inherit canonical Ruff runtime checks, version-drift advisories, and CI
  diagnostic formatting behavior
- AND the strict Ruff command MUST force configured excludes and write JSON diagnostics to a
  repository-local report artifact by default

#### Scenario: strict Ruff advisory audit records non-blocking debt

- GIVEN high-debt Ruff rules remain outside the blocking Ruff lane
- WHEN `di-effect repo check quality strict-audits --mode ruff-advisory` runs
- THEN the audit MUST use the canonical Ruff wrapper with policy-selected advisory selectors
- AND the command MUST collect diagnostics into a repository-local JSON report artifact
- AND the command MUST derive a deterministic repository-local JSON summary artifact from that
  report
- AND the summary MUST compare findings against policy-configured total, rule, and path-root budgets
- AND Ruff findings from that advisory rule set MUST be reported without failing the strict-audit
  lane when they remain within budget
- AND budget regressions MUST fail the strict-audit lane

#### Scenario: strict Ruff ignored-selector advisory records hidden debt

- GIVEN Ruff selectors remain globally ignored in the strict Ruff profile
- WHEN `di-effect repo check quality strict-audits --mode ruff-ignored-advisory` runs
- THEN the audit MUST invoke the repository-owned Ruff wrapper with policy-selected ignored
  selectors
- AND the command MUST clear the configured Ruff ignore list through a Ruff-native inline config
  override
- AND the command MUST collect diagnostics into a repository-local JSON report artifact
- AND the command MUST derive a deterministic repository-local JSON summary artifact from that
  report
- AND the summary MUST compare findings against policy-configured total, rule, and path-root budgets
- AND Ruff findings from that ignored-selector rule set MUST be reported without failing the
  strict-audit lane when they remain within budget
- AND budget regressions MUST fail the strict-audit lane

#### Scenario: Python AST helpers use active parser node shapes

- GIVEN active Python policy helpers inspect AST literals, docstrings, or subscript slices
- WHEN the repository runtime floor is Python 3.12
- THEN those helpers MUST use `ast.Constant` and direct `ast.Subscript.slice` semantics
- AND they MUST NOT retain active `Str`, `NameConstant`, `Num`, `Bytes`, or `Index` compatibility
  branches
- AND focused tests MUST assert the active Python 3.12 parser shape instead of fabricated legacy AST
  nodes

#### Scenario: inline command static string inspection uses current AST literals

- GIVEN active Python AST inspection resolves static string literals for inline command scans
- WHEN a source file contains literal strings, assigned string variables, or literal join calls
- THEN the helper MUST resolve those values through `ast.Constant`
- AND the active helper MUST NOT retain an `ast.Str` fallback branch
- AND focused tests MUST reject reintroducing the legacy string-node lookup

#### Scenario: boolean positional advisory debt is tightened after cleanup

- GIVEN `FBT003` remains a Ruff advisory selector for governed Python sources
- WHEN a cleanup phase converts safe boolean positional call sites to explicit keyword arguments
- THEN the strict Ruff advisory budget MUST be recomputed from the resulting diagnostics
- AND the advisory budget MUST fail future `FBT003` regressions above the recomputed baseline
- AND aggregate rule and path-root budgets MUST be recomputed against the current branch head after
  rebasing instead of preserving stale pre-rebase totals
- AND injected callable boundaries that do not guarantee stable keyword parameter names MAY remain
  in the `FBT003` advisory baseline instead of being rewritten unsafely
- AND the cleanup MUST NOT introduce compatibility wrappers or boolean signature migrations that
  belong to the separate `FBT001` and `FBT002` debt classes

#### Scenario: Typer boolean option defaults use canonical builders

- GIVEN direct Typer option declarations need boolean defaults and flag declarations
- WHEN a cleanup phase removes `FBT003` debt from those declarations
- THEN direct `typer.Option(True|False, ...)` and injected `typer_module.Option(True|False, ...)`
  call sites MUST be replaced with canonical boolean-option builders
- AND the builders MUST keep boolean defaults keyword-only from repository call sites
- AND CLI option names, defaults, callbacks, help text, and injected Typer-compatible modules MUST
  remain behaviorally equivalent
- AND the strict Ruff advisory budget MUST set `FBT003` to zero from the resulting diagnostics

#### Scenario: Typer callback boolean options use keyword-only signatures

- GIVEN Typer command callbacks declare boolean CLI options
- WHEN a cleanup phase removes safe `FBT001` and `FBT002` debt from those callback signatures
- THEN boolean CLI option parameters MUST be placed behind Python keyword-only separators
- AND boolean option defaults in those callback declarations MUST use canonical boolean option
  builders so `FBT003` remains at zero
- AND migrated Typer CLI modules MUST keep the canonical typed `typer_app_main(app)` entrypoint
  shape
- AND command argument names, option names, defaults, callbacks, help text, and help output MUST
  remain behaviorally equivalent
- AND the strict Ruff advisory budget MUST be recomputed from the resulting diagnostics
- AND non-CLI public API signatures MAY remain in the advisory baseline until an API-specific
  migration proves positional callers are not part of the contract

#### Scenario: ignored-selector advisory baseline tests track policy budgets

- GIVEN `.config/tooling/repo/lint_gates.toml` declares Ruff ignored-selector advisory budgets
- WHEN lint-gate policy loader tests assert sampled ignored-advisory budget values
- THEN those assertions MUST match the current policy-configured total, rule, and path-root budgets
- AND ordinary Ruff advisory budget assertions MUST remain distinct from ignored-selector advisory
  budget assertions
- AND protected branch publication MUST run changed tests before accepting the strict-audit baseline

### Requirement: Transition Profile Flow Proof Tests Stay Type-Checkable

Transition profile-flow proof tests that are explicitly targeted by repository quality tooling MUST
avoid known typing diagnostics from generic pytest fixtures or untyped nested JSON payload
assertions.

#### Scenario: targeted transition proof tests are type-checkable

- GIVEN transition profile-flow tests exercise controlled transition runs, workcells, capsules, and
  local filesystem proof closures
- WHEN the repository `ty` quality command targets those tests directly
- THEN the tests MUST pass without diagnostics
- AND the typing fixes MUST preserve the existing runtime assertions and payload semantics

### Requirement: Core Runtime Type Surfaces Stay Ty-Clean

Core runtime helpers targeted by repository type proof lanes MUST express runtime narrowing and
cache generic parameters directly so upgraded `ty` diagnostics do not require local suppressions.

#### Scenario: core type proof accepts runtime narrowing and cache generics

- GIVEN `di-effect repo check quality ty packages/di-effect-core` evaluates computation validation
  and injector cache helpers
- WHEN primitive dependency warning branches access target type metadata and global cache slots use
  `cachetools.TTLCache`
- THEN the implementation MUST guard target metadata access with an explicit runtime type check
- AND the TTL cache field MUST declare key, value, and timer parameter types matching stored objects
- AND the proof MUST pass without suppressing `ty` diagnostics or changing cache behavior

### Requirement: Dependency Floors Match The Terminal Python Epoch

Repository dependency proof lanes MUST keep tests for current direct dependency floors derived from
the owner metadata rather than hard-coded upgraded values.

#### Scenario: direct dependency floors stay aligned with current lock evidence

- GIVEN the canonical dev lock proves a direct runtime dependency at a newer version
- WHEN package dependency consistency and floor checks run
- THEN active package metadata MUST NOT keep stale lower floors for that dependency
- AND generated requirements MUST mirror the updated package metadata

#### Scenario: upgraded locks stay generated from the requirements SSOT

- GIVEN maintainers refresh dependency versions for the active Python support window
- WHEN generated requirements and lockfiles change
- THEN `.txt` manifests MUST be regenerated from package metadata and
  `tool.di_effect.dev_requirements`
- AND `.lock` files MUST be regenerated through the tracked
  `uv pip compile --universal --no-strip-markers` workflow
- AND no root `uv.lock` or alternate package-management authority may be introduced

#### Scenario: optional dependency descriptor matches package metadata

- GIVEN a package optional dependency floor is advanced
- WHEN runtime or registry descriptors expose the same optional dependency
- THEN those descriptors MUST expose the same requirement string
- AND focused tests MUST fail when package metadata and descriptor floors drift apart

#### Scenario: dependency floor tests derive current owner floors

- GIVEN a package owner metadata file declares the active floor for a direct dependency
- WHEN a proof test validates generated requirement projections for that dependency
- THEN the positive expected floor MUST be read from the owner metadata
- AND hard-coded literals MUST be reserved for retired negative-control floors

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present removed runtime support claims, version-suffixed Pydantic optional-family split
identity support claims, retired typing-backport guidance, retired typing-backport executable lane
markers, retired control-plane session-conflict alias markers, retired config-extension alias
markers, retired JSON config-section compatibility markers, retired bootstrap config no-op markers,
or retired MCP auth-token fallback markers, including policy environment-key constants and env
fallback metadata fields, as active authority, and it MUST reject retired CI GitLab skip alias
markers and retired section-governance default-check no-op markers, retired workflow runtime no-op
provider markers, and retired hook-local env fallback markers, retired Python AST literal fallback
markers, retired DocOS registry legacy-key markers, retired decision-ledger legacy Impact migration
markers, and retired active-doc `links.spec` metadata markers, retired doc redirect mapping source
alias markers, and retired module-layout proof section markers, retired optional Pydantic compat
import alias markers, and retired Python module command markers, and retired env/bootstrap command
markers in active source.

#### Scenario: active docs cannot preserve retired runtime guidance

- GIVEN an active ADR, data-platform guide, blueprint, planning note, example, skill reference,
  package file, tool file, or githook surface contains a removed runtime support-window marker,
  short runtime-floor marker, or version-suffixed Pydantic optional-family split identity marker
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND maintainers MUST update the active surface to the current Python 3.12 epoch or move the fact
  into historical archive evidence

#### Scenario: active source cannot preserve retired section-governance check no-ops

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired
  section-governance default-check no-op command markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND active command surfaces MUST use the section-governance default check mode without that
  retired flag

#### Scenario: active source cannot preserve retired workflow runtime no-op providers

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired workflow
  runtime no-op provider markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND workflow runtime provider resolution MUST fail closed or use a supported runtime provider

#### Scenario: active source cannot preserve retired hook-local env fallbacks

- GIVEN active package, tool, CI, githook, or active document surfaces introduce the retired
  `.githooks/_hook/repo/env.py` surface, `_hook.repo.env` import path, or hook-local env/text
  fallback helper markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND hook runtime code MUST use the canonical repo env and stdlib text helper modules directly

#### Scenario: active source cannot preserve retired global registry failure shells

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired global
  map-backend, config-loader, or config-source mutation/reset shell names or their removed-runtime
  error messages
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND active callers MUST use explicit selection or registry construction APIs directly

#### Scenario: active source cannot preserve retired CDC field-alias failure shells

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired CDC field
  alias rejection helpers, removed error messages, or old event-field names
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND CDC event normalization MUST use the canonical event schema directly without historical alias
  rejection branches

#### Scenario: active source cannot preserve retired Python AST literal fallbacks

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired Python AST
  literal fallback markers such as old string-node classes or `getattr(node, "s")` lookup branches
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND active AST helpers MUST use Python 3.12 parser node shapes directly

#### Scenario: active source cannot preserve retired DocOS registry legacy keys

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired DocOS
  registry `docs` or `entries` input-key compatibility markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND DocOS registry readers MUST consume the canonical `documents` key directly

#### Scenario: active source cannot preserve retired decision-ledger Impact migration paths

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired
  decision-ledger five-cell parsing or Impact-column migration markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND decision-ledger readers and guards MUST consume canonical six-cell rows directly

#### Scenario: active docs cannot preserve retired OpenSpec links.spec metadata

- GIVEN active document surfaces introduce retired singular `links.spec` metadata rows that point at
  OpenSpec capability specs
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND active OpenSpec metadata links MUST use canonical `links` list entries or `links.specs`
  collection items

#### Scenario: active source cannot preserve retired doc redirect mapping source aliases

- GIVEN active package, tool, CI, githook, or active document surfaces introduce the retired doc
  redirect mapping source alias name
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND redirect mapping duplication checks MUST use the canonical `DocRedirectMappingSource` class
  directly

#### Scenario: active source cannot preserve retired module-layout proof section headers

- GIVEN active package, test, tool, CI, or githook surfaces introduce retired module-layout proof
  section headers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND the module-layout normalizer MUST report those headers as unknown instead of absorbing them
  into proof helper sections

#### Scenario: active source cannot preserve retired optional Pydantic compat import aliases

- GIVEN active package, test, tool, CI, or githook surfaces introduce the retired optional Pydantic
  module import alias as `compat`
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND optional Pydantic tests and callers MUST import the canonical helper callables directly

#### Scenario: active source cannot preserve retired Python module command invocations

- GIVEN active package, test, tool, CI, or githook surfaces introduce retired direct module command
  invocations that have public command-plane replacements
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND CLI inventory tests MUST use broad command-plane entrypoint assertions rather than preserving
  per-command retired module strings

#### Scenario: active source cannot preserve retired env/bootstrap command invocations

- GIVEN active package, test, tool, CI, githook, onboarding, runbook, generated inventory, or
  OpenSpec surfaces introduce retired env/bootstrap module invocation forms
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND env command surface tests MUST reuse the residue-boundary marker instead of preserving
  per-command retired bootstrap strings

#### Scenario: residue-boundary helper surfaces stay inventoried

- GIVEN the residue-boundary policy uses a package-owned CLI helper surface for retired command
  marker patterns
- WHEN runtime surface registry projections enumerate package-owned policy check CLI surfaces
- THEN the helper surface MUST be listed in the canonical policy surface inventory
- AND surface migration closure proof MUST treat that helper as a tracked canonical source

#### Scenario: active source cannot preserve retired MCP auth fallback environment keys

- GIVEN active package, policy, tool, CI, githook, or active document surfaces introduce retired MCP
  auth fallback environment-key markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND active policy constants and operational examples MUST use the current work-tracking
  authentication contract without fallback keys

#### Scenario: historical records remain outside active residue authority

- GIVEN archived OpenSpec history or release history records contain removed runtime or
  version-suffixed Pydantic facts as historical evidence
- WHEN the residue-boundary proof scans active repository surfaces
- THEN the proof MUST NOT require rewriting archived or release-history records as current guidance
- AND active documentation MUST still fail if it repeats those facts as live support policy

#### Scenario: active CI guidance must use canonical optional Pydantic lanes

- GIVEN `.config/ci/` contains active hosted CI guidance, templates, scripts, emulators, or policy
  data
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST scan those CI surfaces for active epoch residue
- AND non-canonical optional Pydantic identity claims MUST be reported before merge
- AND current CI guidance MUST describe terminal `optional-pydantic{,-profile}` lanes as the current
  optional proof lanes

#### Scenario: active decision guidance cannot recommend retired typing backports

- GIVEN an active ADR template or accepted ADR recommends using a typing backport as an admitted
  missing-surface dependency
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND active decision guidance MUST direct authors to stdlib typing surfaces unless a new governed
  Python portability contract admits future typing-backport use

#### Scenario: active source cannot preserve retired typing-backport executable lanes

- GIVEN active package, tool, CI, githook, or active document surfaces introduce typing-backport
  dependency-lane markers such as `typing_backport_canonical_module`,
  `required_typing_backport_dependency`, or `uses_typing_extensions`
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those identifiers only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired control-plane session aliases

- GIVEN active package, tool, CI, githook, or active document surfaces introduce the retired
  shared-checkout session-conflict compatibility callable or its wrapper-only wording
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those identifiers only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired config extension aliases

- GIVEN active package, tool, CI, githook, or active document surfaces introduce the retired `.tml`
  config-extension alias
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep that extension literal only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired JSON config-section compatibility

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired JSON
  config-section compatibility markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those markers only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired bootstrap config no-ops

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired bootstrap
  config no-op markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those markers only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired MCP auth-token fallback controls

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired MCP
  auth-token fallback flags, helper names, runtime parameter markers, or fallback metadata fields
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those markers only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired CI GitLab skip aliases

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired CI GitLab
  skip alias markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those markers only as forbidden-surface evidence

### Requirement: Python Quality Cache Preflight Matches Tool Target Semantics

Python quality proof lanes MUST use the same cacheable target semantics in policy preflight that
their canonical CLI runtimes use during execution.

#### Scenario: pydoclint directory targets cache as concrete file batches

- GIVEN `pydoclint` receives a default or explicit directory target that resolves to Python files
- WHEN the command runs with scoped cache enabled
- THEN the cache key MUST be based on the concrete Python file batch
- AND policy preflight MUST be able to skip the process on a subsequent run when that file-batch
  fingerprint is fresh

#### Scenario: mypy full-config runs cache only when config files define concrete scope

- GIVEN `mypy` runs without explicit target paths
- AND `[tool.mypy].files` resolves to concrete Python files
- WHEN the command succeeds with scoped cache enabled
- THEN the run MUST save a dedicated full-config cache entry
- AND a subsequent policy preflight run MAY skip process startup only when the full-config
  fingerprint is fresh

#### Scenario: explicit target selector misses do not widen to default cache hits

- GIVEN a Python quality command uses an explicit target selector such as `--targets-file`
- AND that selector cannot be resolved
- WHEN policy preflight evaluates the step
- THEN the step MUST be treated as a cache miss
- AND preflight MUST NOT fall back to default targets or full-config cache entries

### Requirement: Strict Audit Cache Reuse Survives Linked Worktree Closeout

Strict audit proof warmed in one linked checkout MUST remain reusable from another linked checkout
when repo-owned inputs and local tool runtime are equivalent.

#### Scenario: strict audit default cache path is shared by linked worktrees

- GIVEN a linked task worktree runs `di-effect repo check quality strict-audits --cache`
- AND the command does not pass `--cache-path`
- AND `DI_EFFECT_STRICT_AUDITS_CACHE_PATH` is not set
- WHEN the command resolves its cache path
- THEN the default cache file MUST live under the primary checkout's `var/cache`
- AND explicit cache path overrides MUST still take precedence

#### Scenario: strict audit repo-state runtime is worktree-neutral

- GIVEN two linked worktrees contain identical repo-owned strict audit config inputs
- AND their strict audit tool executable identities match
- WHEN strict audit repo-state runtime fingerprints are computed
- THEN the runtime fingerprints MUST match
- AND policy preflight MAY skip strict-audit process startup from the shared cache

### Requirement: Agent Directive Cache Fingerprints

Agent-directive cache fingerprints MUST represent governed directive inputs with repository-relative
content and existence signals, and MUST exclude runtime cache artifacts.

#### Scenario: runtime cache directories do not invalidate agent directives

- GIVEN a clean agent-directive fingerprint has been computed
- WHEN Python runtime cache directories such as `__pycache__` appear under directive import-scan
  roots
- THEN the agent-directive fingerprint MUST remain unchanged

#### Scenario: identical worktree content has the same fingerprint

- GIVEN two linked worktrees contain identical agent directive inputs
- WHEN their agent-directive fingerprints are computed
- THEN the fingerprints MUST match

#### Scenario: governed directive input changes still invalidate cache

- GIVEN a clean agent-directive cache entry exists
- WHEN a governed directive JSON, rules projection, command registry file, import-scan Python
  source, or governed deleted path changes
- THEN the agent-directive fingerprint MUST change

### Requirement: Strict Audit Cache Fingerprints Are Worktree Portable

Strict-audit cache fingerprints for repository-owned inputs MUST be stable across linked worktrees
when file content, selected modes, configs, scopes, and external tool tokens are unchanged.

#### Scenario: identical worktrees share a strict-audit cache fingerprint

- GIVEN a primary checkout and a linked task worktree contain identical strict-audit config and
  governed files
- AND those files have different absolute paths or filesystem mtimes
- WHEN strict-audit cache fingerprints are computed for the same selected mode set
- THEN the fingerprints MUST match

#### Scenario: governed content changes invalidate the cache

- GIVEN a strict-audit cache fingerprint was computed for a governed Markdown or Python file
- WHEN that governed file's content changes
- THEN the strict-audit fingerprint MUST change

#### Scenario: strict Ruff report artifacts participate in cache reuse

- GIVEN a strict Ruff audit cache entry was computed with a requested JSON report output path
- WHEN the requested Ruff report output path changes
- THEN the strict-audit fingerprint MUST change
- AND a Ruff strict-audit cache hit MUST NOT skip Ruff execution when the requested report artifact
  is missing

#### Scenario: Ruff advisory report artifacts participate in cache reuse

- GIVEN a Ruff advisory audit cache entry was computed with requested advisory rules, requested JSON
  report and JSON summary output paths, and policy-configured advisory budgets
- WHEN the advisory rule set, report output path, summary output path, or advisory budget changes
- THEN the strict-audit fingerprint MUST change
- AND policy preflight and strict-audit cache hits MUST NOT skip Ruff advisory execution when the
  requested advisory report or summary artifact is missing

### Requirement: Strict Audit Cache State Follows Configured Audit Scope

Strict-audit repo-state cache invalidation MUST use the configured strict-audit command scope for
the selected audit modes instead of broad repository-wide file globs.

#### Scenario: unscoped skill Markdown does not invalidate Markdown strict audits

- GIVEN a strict-audit cache entry exists for a Markdown strict-audit mode
- AND `skills/<skill>/SKILL.md` is outside the configured strict-audit Markdown and Vale scopes
- WHEN the repo-state cache validity for that mode is computed
- THEN the skill Markdown path MUST NOT be part of the invalidation scope
- AND the strict-audit cache MAY remain valid when no configured strict-audit input changed

#### Scenario: configured docs Markdown remains an invalidator

- GIVEN a strict-audit cache entry exists for a Markdown strict-audit mode
- AND `docs/**.md` is inside the configured strict-audit Markdown or Vale scope
- WHEN a docs Markdown path changes
- THEN the repo-state cache validity for the affected mode MUST include that path
- AND the strict-audit cache MUST be invalidated unless a more specific cache proof matches

#### Scenario: scoped Vale reuse checks only changed prose files after a clean full audit

- GIVEN a clean `strict-audits:vale` cache entry exists for an earlier head
- AND the current strict-audit runtime fingerprint matches that cached entry
- AND the current worktree is clean
- AND Git reports changed Markdown files inside the configured Vale scope between the cached head
  and the current head
- WHEN `di-effect repo check quality strict-audits --cache --mode vale` runs
- THEN it MAY run Vale only on those changed Markdown files
- AND it MUST update the normal Vale cache entry only after that scoped Vale run succeeds
- AND it MUST fall back to the full Vale audit when the runtime fingerprint changes, the worktree is
  dirty, or no scoped changed Markdown files can be proven

### Requirement: Hosted Secret Scan Scope Separates Commit And Historical Proofs

Hosted secret-scan proof lanes MUST block ordinary push and merge-request pipelines on changed
commit-range leaks while reserving full-repository historical secret scans for scheduled pipelines.

#### Scenario: ordinary hosted CI scans the changed commit range

- GIVEN a hosted GitHub Actions or GitLab pipeline runs for a push or merge request
- WHEN the `gitleaks` job executes
- THEN the job MUST run a gitleaks binary scan over the available changed commit range
- AND the job MUST NOT run the full-repository gitleaks scan

#### Scenario: scheduled hosted CI keeps full-repository secret coverage

- GIVEN a hosted GitHub Actions or GitLab pipeline runs from the schedule trigger
- WHEN the `gitleaks` job executes
- THEN the job MUST run the full-repository gitleaks binary scan
- AND the job MUST keep the gitleaks binary JSON report path available for artifacts

#### Scenario: hosted gitleaks uses thin binary bootstrap

- GIVEN a hosted GitHub Actions or GitLab pipeline runs for a push, merge request, or schedule
- WHEN the `gitleaks` job prepares its runtime
- THEN the job MUST NOT install the full repository development dependency lock
- AND the job MUST NOT install pre-commit for hosted secret scanning
- AND the job MUST install only the system tools and gitleaks binary needed for secret scanning

#### Scenario: GitLab gitleaks does not write shared dependency or policy caches

- GIVEN hosted GitLab runs the `gitleaks` job
- WHEN the job completes
- THEN the job MUST NOT inherit the global dependency cache
- AND the job MUST NOT inherit the global policy-result cache
- AND the job MUST NOT run the global policy-cache finalizer

### Requirement: Gitleaks False-Positive Policy Uses Stable Configuration

Stable secret-scan false-positive policy MUST live in a shared gitleaks configuration instead of
line-sensitive commit fingerprints when the false positive is tied to a generated schema surface.

#### Scenario: policy registry schema keys are allowlisted by path and line pattern

- GIVEN policy registry JSON or TOML files contain schema metadata fields named `key`
- WHEN pre-commit, hosted CI, or the repo-local gitleaks wrapper runs gitleaks
- THEN the run MUST load `.gitleaks.toml`
- AND policy-registry `key = "policy.*"` metadata MUST be treated as an approved false positive
- AND `.gitleaksignore` MUST remain reserved for exceptional fingerprint suppressions

#### Scenario: schema-normalization key parameters are allowlisted by path and line pattern

- GIVEN schema-normalization Python helpers accept a parameter named `key`
- WHEN the repo-local gitleaks wrapper scans the working tree without git history
- THEN the run MUST load `.gitleaks.toml`
- AND `key: str` helper signatures in the schema-normalization owner MUST be treated as approved
  false positives

### Requirement: Format Selection Gates Block Retired Format Surfaces

Format selection MUST fail repository-owned files that use retired or noncanonical formats, even
when the same extension remains valid for other tool-bound paths.

#### Scenario: exact retired format path fails

- GIVEN format-selection policy declares an exact disallowed file path with migration guidance
- AND that file exists in the selected full or changed scope
- WHEN `di-effect repo check quality format-selection` evaluates the scope
- THEN the gate MUST fail
- AND the report MUST include the rejected path and migration guidance

### Requirement: Ty Proof Lanes Resolve Repository Runtime Paths

Repository `ty` proof lanes MUST statically resolve the same repository-local import roots that repo
command entrypoints expose at runtime.

#### Scenario: package-level ty resolves repo-local example imports

- GIVEN a governed package source file imports a repo-local `examples.*` module
- AND runtime entrypoints include the repo root in the repository Python path
- WHEN `di-effect repo check quality ty` targets the owning package or changed package batch
- THEN the generated `ty` command MUST include a static search path for the repo root
- AND the `examples.*` import MUST be resolved without adding forwarding modules or alias shells

#### Scenario: stable ty upgrades keep proof payload helpers type-checkable

- GIVEN stable `ty` reports stricter generic collection or dynamic payload diagnostics in governed
  proof-helper code
- WHEN package-level `di-effect repo check quality ty` runs for the affected package
- THEN the repair MUST narrow dynamic payload boundaries explicitly
- AND the repair MUST preserve existing rendering, ordering, and validation semantics

### Requirement: Core Computation Dependency Validation Stays Mypy-Clean

Core computation dependency-validation helpers MUST preserve mypy-clean type narrowing under the
active proof lane without adding redundant casts after a value is already narrowed.

#### Scenario: primitive dependency warning uses the narrowed target type directly

- GIVEN `Computation.validate_dependencies` has narrowed an injected dependency target before
  checking primitive dependency types
- WHEN `di-effect repo check quality mypy` evaluates the core computation module
- THEN the primitive-type warning branch MUST use the narrowed target type directly
- AND the proof MUST NOT require a redundant cast to access the target type name or warning payload

### Requirement: Policy Check CLI Surface Inventory Covers Public Helpers

Policy check CLI proof MUST keep every public module under the policy check CLI tree represented in
the canonical surface inventory, including helper modules that support command-plane check leaves
but are not direct policy-file-backed registry entries.

#### Scenario: public helper under policy check CLI tree is inventoried

- GIVEN a public helper module exists under
  `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/`
- AND the helper is not an `__init__.py` package boundary
- WHEN the surface-registry projection and surface-migration closure tests run
- THEN the helper path MUST appear in `TRACKED_CANONICAL_SURFACE_SOURCE_PATHS`
- AND maintainers MUST register the helper through the canonical surface registry rather than hiding
  it behind a forwarding wrapper or deleting the closure proof.

### Requirement: Remote Changed-Scope Import Style Uses Full Module Namespace Imports

Remote changed-scope policy proof MUST reject package submodule projection imports and require full
module namespace imports for module bindings.

#### Scenario: remote pushed delta rejects package submodule projection imports

- GIVEN a pushed branch delta touches Python modules or tests
- WHEN remote changed-scope policy runs the import-style proof
- THEN submodule namespace bindings MUST use `import package.submodule as local_name`
- AND `from package import submodule` forms MUST fail with the concrete file and line.

### Requirement: Delegated Check Help Preserves Declared Usage

Repository proof lanes MUST preserve declared check usage strings when command-plane delegation
renders package-owned check help.

#### Scenario: RootIssueCheck usage retains option details

- GIVEN a package-owned `RootIssueCheck` declares a usage string with option details
- WHEN the unified command plane delegates a `--help` request to that check
- THEN the rendered help MUST use the declared usage string
- AND the command-plane injected public command name MUST only be used when the check does not
  declare usage

### Requirement: Python lint authority is Ruff-owned

Python style-lint proof MUST use Ruff as the active lint runner. Standalone flake8 configuration
surfaces MUST NOT become tracked CI or policy inputs unless a new dated OpenSpec change explicitly
adds a non-Ruff proof requirement.

#### Scenario: standalone flake8 config surfaces stay retired

- GIVEN the repository Python style-lint lane is governed by Ruff
- WHEN config-layout or root-layout policy evaluates tracked repository configuration
- THEN `.config/lint/python` MUST reject standalone flake8 config filenames
- AND root `.flake8` and `setup.cfg` MUST remain outside tracked root entrypoints
- AND Ruff `flake8-*` rule-family configuration MAY remain only under Ruff-owned configuration
  tables

### Requirement: Ruff rule posture is inventoried

Quality-tooling inventory proof MUST expose the Ruff rule posture used by repository Python lint
gates so selector coverage, preview enablement, formatter coupling, and per-file ignore growth are
reviewable from generated artifacts.

#### Scenario: quality inventory renders Ruff selector posture

- GIVEN Ruff is the repository Python style-lint authority
- WHEN quality-tooling inventory generation or check builds its lint config inventory
- THEN the inventory MUST record Ruff `select`, `extend-select`, strict-profile `extend-select`,
  ignored selectors, preview enablement, formatter quote coupling, and per-file ignore entries
- AND the generated Markdown artifact MUST render Ruff rule posture, selector sets, formatter
  coupling, and per-file ignore tables

### Requirement: Documentation quality CLI boolean defaults preserve strict advisory budget

Documentation quality CLI surfaces with true-default boolean flags MUST use the canonical boolean
option builder so the strict Ruff advisory budget remains free of `FBT003` findings.

#### Scenario: Sphinx Mermaid artifact flags use the canonical true-default builder

- GIVEN the Sphinx Mermaid artifact check exposes `--require-svg/--allow-no-svg`
- WHEN its true-default option is declared for the public `di-effect` command plane
- THEN the declaration MUST use the canonical `true_option` builder
- AND its option names, default, callback behavior, and help text MUST remain equivalent
- AND strict Ruff advisory proof MUST report zero `FBT003` findings

### Requirement: Runtime-owned Python proof tools take precedence over ambient wrappers

Repository proof commands that discover Python executables MUST prefer a matching executable
colocated with the active interpreter before falling back to ambient `PATH` candidates.

#### Scenario: stale ambient Import Linter wrapper cannot supersede the active runtime

- GIVEN the active interpreter provides a working `lint-imports` executable
- AND ambient `PATH` contains a same-named wrapper whose interpreter is unavailable
- WHEN `di-effect repo check quality import-linter` runs
- THEN the command MUST invoke the executable colocated with the active interpreter
- AND the configured Import Linter contracts MUST execute without relying on the stale wrapper

#### Scenario: host tool remains available when the active runtime has no sibling

- GIVEN the active interpreter has no executable matching a requested tool name
- AND ambient `PATH` resolves that tool name
- WHEN repository command discovery resolves the executable
- THEN it MUST return the ambient `PATH` executable

### Requirement: Strict Ruff Ignored Advisory Budgets Remain No-Growth

The strict Ruff ignored-advisory audit MUST enforce configured total, rule, and path-root budgets.
When a governed source change exceeds a path-root allowance, maintainers MUST repair the diagnostic
in its canonical owner instead of raising the budget to admit the regression.

#### Scenario: governed source introduces one ignored advisory regression

- GIVEN `packages/di-effect-governance` is at its configured ignored-advisory path-root budget
- AND a source change adds one ignored Ruff diagnostic in that path root
- WHEN `di-effect repo check quality strict-audits --mode ruff-ignored-advisory` runs
- THEN the audit MUST fail with the exceeded path-root budget
- AND the maintainer MUST remove the new diagnostic from its canonical source without increasing a
  Ruff selector or budget

#### Scenario: source repair restores the configured proof baseline

- GIVEN a strict ignored-advisory path-root budget is exceeded by a newly introduced diagnostic
- WHEN the diagnostic is removed without changing budget configuration
- THEN the strict advisory audit MUST pass with no budget violations
- AND focused runtime tests MUST preserve the changed owner's behavior

### Requirement: Default pre-commit lanes reject staged credential ingress

Both the default fast lane and the canonical full lane MUST run a repository-versioned staged
gitleaks scan before accepting a commit. The staged scan MUST use `.gitleaks.toml`, redact any
matched value, and remain independent of workstation-only credential tooling.

#### Scenario: Default fast lane blocks a staged credential

- GIVEN the tracked commit hook selects `.pre-commit-fast.yaml`
- WHEN a staged file matches the active gitleaks policy
- THEN the `gitleaks-staged` pre-commit hook MUST reject the commit
- AND the diagnostic MUST NOT disclose the matched value.

#### Scenario: Full lane preserves manual full-tree scan

- GIVEN a maintainer invokes the canonical full configuration's manual gitleaks hook
- WHEN the secret-scan workflow runs
- THEN it MUST retain the existing manual gitleaks contract
- AND the staged guard MUST not require the macOS-only `credential-governance` executable.

[config-format-selection]: ../../../.config/tooling/repo/format_selection.toml
[contract-artifact-defaults-absolute]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py
[contract-artifact-defaults-python]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py
[contract-artifact-defaults-retained]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py
[contract-artifact-defaults-text]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py
[implementation-artifact-layout-governance]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py
[implementation-artifact-layout-python]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py
[implementation-artifact-layout-text]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/layout.py
