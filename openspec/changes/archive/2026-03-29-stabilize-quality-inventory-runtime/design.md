# Design: Stabilize quality inventory runtime

______________________________________________________________________

## Context

The broken branch state had one specific inconsistency: `scripts/generate/generate_quality_tool_inventory.py`
imported package-layer quality inventory helpers that were not fully tracked on `origin/dev`, and
those imports were evaluated in contexts where the host process could already have a stale installed
`di_effect_tooling` package loaded.

That meant the runtime chain could fail in two different but related ways:

- direct `python scripts/...` execution could resolve an older installed package that did not ship
  the new helper modules
- package-style imports under `scripts.*` could still miss the checkout-local helper modules if the
  top-level `di_effect_tooling` package had already been loaded from somewhere else

The implementation goal is not to redesign repository bootstrap globally. It is to make the
quality inventory runtime chain self-consistent again while keeping the helper logic consolidated in
`di_effect_tooling.repo`.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- restore a fully tracked package-layer implementation for quality inventory analysis and rendering
- keep the quality inventory generator and compatibility wrappers loadable in direct script and test
  import contexts
- ensure checkout-local helper modules win over stale installed-package state for the repaired
  entrypoints
- preserve the package-layer helper modules as the single implementation source of truth

**Non-Goals:**

- repository-wide unification of every script bootstrap pattern
- reviving `scripts._shared` as a second helper implementation layer
- changing the generated inventory schema or hosted-CI validation semantics

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - package-layer quality inventory helpers under `di_effect_tooling.repo`
  - direct script entrypoints under `scripts/`
  - targeted bootstrap logic that makes checkout-local package sources visible before helper imports

- Rejected parallel workflow:

  - restoring a second script-private helper tree under `scripts._shared`, because that would
    recreate duplicate ownership for the same inventory logic and leave package-layer callers and
    script callers on diverging implementations

______________________________________________________________________

## Decisions

- Decision: keep `di_effect_tooling.repo.quality_tool_inventory_*` as the canonical implementation
  surface.

  - Rationale: the generator already points at package-layer helpers, and a package surface is the
    right owner for reusable analysis and rendering logic.

- Decision: repair the direct entrypoints with a pure-stdlib early bootstrap before any
  `di_effect_tooling.*` import that depends on the new helper modules.

  - Rationale: direct script execution must not depend on the host environment having the newest
    package build already installed.

- Decision: extend already-loaded package search paths when bootstrap detects tracked checkout
  `src` directories.

  - Rationale: inserting new `sys.path` entries alone is not enough once Python has already loaded
    `di_effect_tooling` or one of its package subpaths from a different location.

- Decision: keep the bootstrap helper local to the affected hotfix entrypoints instead of widening
  the blast radius into a repo-wide script bootstrap refactor.

  - Rationale: this change is a runtime consistency repair, not a broad script-platform redesign.

______________________________________________________________________

## Risks / Trade-offs

- Risk: the local bootstrap snippet now exists in three files.

  - Mitigation: keep the snippet minimal and isolated to the repaired entrypoints; a later cleanup
    can consolidate bootstrap once a repo-wide pattern is intentionally designed.

- Risk: package-path extension could mask environment drift during local development.

  - Mitigation: the behavior is intentional for direct checkout execution and still prefers tracked
    repo sources, which is the desired contract for repository-governed entrypoints.

- Risk: restoring missing package modules could drift from wrapper behavior.

  - Mitigation: wrappers remain thin delegates into the package-layer helpers rather than carrying
    their own implementation logic.

______________________________________________________________________

## Migration Plan

- add the missing tracked quality inventory helper modules under `di_effect_tooling.repo`
- patch the generator and compatibility wrappers to bootstrap checkout-local package visibility
  before helper imports
- verify `--help`, `--check`, generation, Ruff, and targeted unit coverage in a clean worktree
- merge the hotfix onto `dev` without reopening the already-closed hosted-CI change scope

______________________________________________________________________

## Open Questions

- Should a later cleanup extract a shared pure-stdlib early-bootstrap helper for script entrypoints
  that need checkout-local package precedence, or is the current script-local pattern sufficient?
