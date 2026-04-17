# Runtime Boundary Loading Specification

---

## Purpose

Approved runtime loading patterns used to preserve static architecture boundaries.

---

## Requirements

### Requirement: Temporal Maintenance Scripts Respect Layer Boundaries

Temporal maintenance entrypoints MUST avoid static imports that violate the repository's enforced layer direction.

#### Scenario: Maintenance script needs a governance or orchestration helper

- GIVEN a Temporal maintenance command that depends on a helper outside its allowed static import boundary
- WHEN the script resolves that dependency
- THEN it MUST do so through the approved runtime-loading path or local fallback
- AND the architecture gate MUST not detect a static cross-layer import violation

#### Scenario: Integration env constants remain policy-compliant

- GIVEN an integration constants module used by Temporal maintenance workflows
- WHEN it resolves tracked env defaults
- THEN it MUST use the runtime tooling lookup instead of hard-coded cross-layer literals
- AND existing runtime behavior remains intact

### Requirement: Repo Runtime Scripts Delegate Through Package-Owned Canonical Surfaces

Repo runtime, proof, and hook entrypoints that need reusable behavior MUST load that behavior from
package-owned canonical surfaces under `di_effect_tooling.repo` instead of importing other scripts
as shared library modules or re-implementing duplicated policy logic inline.

#### Scenario: script entrypoint needs shared runtime logic

- GIVEN a script under [`scripts/maintenance/`](../../../../../scripts/maintenance/),
  [`scripts/run/`](../../../../../scripts/run/), or
  [`scripts/generate/`](../../../../../scripts/generate/) needs reusable runtime or proof logic
- WHEN maintainers factor that behavior for reuse
- THEN the canonical implementation MUST live under `di_effect_tooling.repo`
- AND the script entrypoint MUST delegate to that package-owned surface instead of another script

#### Scenario: direct script execution remains valid after canonicalization

- GIVEN an operator runs one touched entrypoint through `python scripts/...`
- WHEN the entrypoint initializes its repo-local import context
- THEN it MUST bootstrap before any repo-local script imports that still require that context
- AND the delegated package-owned runtime behavior MUST remain executable through the direct script
  path

#### Scenario: hook entrypoint loads shared branch-promotion logic from the active worktree

- GIVEN one git hook entrypoint needs reusable branch-promotion rule evaluation
- WHEN the hook resolves that canonical helper
- THEN the implementation MUST live under `di_effect_tooling.repo`
- AND the hook-side loader MUST resolve that helper from the active worktree instead of keeping a
  duplicated inline evaluator inside the hook file

### Requirement: Quality Inventory Entrypoints Bootstrap Tracked Package Helpers

Quality inventory entrypoints MUST bootstrap the tracked repository root and package source paths
before importing repo-local `di_effect_tooling.repo.quality_tool_inventory_*` helper modules, and
those entrypoints MUST keep the tracked helper modules importable even when the host process has
already loaded an older installed `di_effect_tooling` package.

#### Scenario: Direct script execution resolves tracked helper modules

- GIVEN a maintainer runs `python scripts/generate/generate_quality_tool_inventory.py --help` from
  a repository checkout
- AND the host environment may contain an older installed `di_effect_tooling` package
- WHEN the quality inventory generator loads its shared analysis or Markdown helper modules
- THEN it MUST bootstrap the checkout's repo root and package `src` paths before those helper
  imports
- AND the command MUST resolve the tracked repo helper modules instead of failing on missing
  installed-package submodules

#### Scenario: Preloaded package state still resolves checkout-local helper modules

- GIVEN the host process has already imported `di_effect_tooling` from a non-checkout installation
- WHEN a quality inventory script module is imported through the tracked `scripts.*` package
  surface
- THEN the entrypoint bootstrap MUST extend the loaded package search path so the checkout-local
  `di_effect_tooling.repo.quality_tool_inventory_*` modules remain importable
- AND the script MUST continue delegating inventory implementation to the tracked package-layer
  helper modules rather than reviving duplicate script-private helpers

### Requirement: Governed Direct Script Entrypoints Bootstrap Tracked Package Imports

Governed direct script entrypoints MUST bootstrap tracked package imports before package-owned
runtime helpers load from the checkout. Touched entrypoints under `scripts/generate`,
`scripts/maintenance`, and `scripts/run` MUST make that bootstrap succeed even when the operator
uses a plain `python scripts/...` path.

#### Scenario: direct path execution loads tracked package helpers

- GIVEN an operator runs one touched entrypoint through `python scripts/... --help`
- WHEN the interpreter initializes the entrypoint from its script directory
- THEN the entrypoint MUST bootstrap the checkout-local repo and package import paths before tracked
  package helper imports execute
- AND the command MUST succeed without requiring `python -m` execution

#### Scenario: package imports still prefer checkout-local helper modules after bootstrap

- GIVEN the host process may already have a non-checkout `di_effect_tooling` installation loaded
- WHEN a touched entrypoint imports its tracked package-owned runtime helpers after bootstrap
- THEN the checkout-local package paths MUST remain visible to the loaded package namespace
- AND the entrypoint MUST continue delegating behavior to the tracked package owner instead of a
  duplicated script-private implementation

### Requirement: Skill Discovery Ignores Primary Worktree Fallback For Non-Checkout Roots

Skill-discovery input resolution MUST treat nested temp or report directories without a local `.git`
marker as non-checkout roots, even when those directories live under a real checkout.

#### Scenario: nested report root does not inherit sibling worktree artifacts

- GIVEN skill discovery evaluates a nested report or temp directory under a checkout
- AND that nested root does not contain its own `.git` marker
- WHEN input resolution evaluates primary-worktree fallbacks for chronicle or test-report artifacts
- THEN it MUST treat the nested root as a non-checkout root
- AND it MUST NOT resolve sibling worktree reports or coverage files as if they belonged to the
  configured root
- AND it MUST ignore surrounding `DI_EFFECT_TEST_REPORT_DIR` and `DI_EFFECT_COVERAGE_XML` runtime
  env when those env values point outside the non-checkout root
