# Delta for runtime-boundary-loading

______________________________________________________________________

## ADDED Requirements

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
