# Runtime Boundary Loading Specification

---

## Purpose

Approved runtime loading patterns used to preserve static architecture boundaries.

---

## Requirements

### Requirement: Temporal Maintenance Scripts Respect Layer Boundaries

Temporal maintenance entrypoints MUST avoid static imports that violate the repository's enforced
layer direction.

#### Scenario: Maintenance script needs a governance or orchestration helper

- GIVEN a Temporal maintenance command that depends on a helper outside its allowed static import
  boundary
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

- GIVEN a script under
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/`][implementation-maintenance-commands]
  or
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/`][implementation-run-commands]
  needs reusable runtime or proof logic
- WHEN maintainers factor that behavior for reuse
- THEN the canonical implementation MUST live under `di_effect_tooling.repo`
- AND the script entrypoint MUST delegate to that package-owned surface instead of another script

#### Scenario: direct script execution remains valid after canonicalization

- GIVEN an operator launches one touched entrypoint directly from its file path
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

#### Scenario: hook runtime env and text helpers use canonical package owners

- GIVEN git hook runtime modules need process-env merging, tools env-file resolution, or commit
  message text-line reading
- WHEN those modules resolve the helper behavior after the hook entrypoint has bootstrapped repo
  import paths
- THEN they MUST import the canonical package-owned helpers directly from
  `di_effect_tooling.repo.env` or `di_effect_stdlib.io.text`
- AND they MUST NOT preserve a `.githooks/_hook/repo/env.py` fallback implementation or forwarding
  shell

### Requirement: Quality Inventory Entrypoints Bootstrap Tracked Package Helpers

Quality inventory entrypoints MUST bootstrap the tracked repository root and package source paths
before importing repo-local `di_effect_tooling.repo.quality_tool_inventory_*` helper modules, and
those entrypoints MUST keep the tracked helper modules importable even when the host process has
already loaded an older installed `di_effect_tooling` package.

#### Scenario: Command-plane execution resolves tracked helper modules

- GIVEN a maintainer runs `di-effect repo quality-inventory generate --help` from a repository
  checkout
- AND the host environment may contain an older installed `di_effect_tooling` package
- WHEN the quality inventory generator loads its shared analysis or Markdown helper modules
- THEN it MUST bootstrap the checkout's repo root and package `src` paths before those helper
  imports
- AND the command MUST resolve the tracked repo helper modules instead of failing on missing
  installed-package submodules

#### Scenario: Preloaded package state still resolves checkout-local helper modules

- GIVEN the host process has already imported `di_effect_tooling` from a non-checkout installation
- WHEN a quality inventory script module is imported through the tracked
  `di_effect_tooling.repo.quality_tool_inventory.cli.generate` package surface
- THEN the entrypoint bootstrap MUST extend the loaded package search path so the checkout-local
  `di_effect_tooling.repo.quality_tool_inventory_*` modules remain importable
- AND the entrypoint MUST continue delegating inventory implementation to the tracked package-layer
  helper modules rather than reviving duplicate execution-surface private helpers

[implementation-maintenance-commands]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/
[implementation-run-commands]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/
