# Design: Retire proof waivers

## Context

This change crosses proof governance and document lifecycle boundaries:

1. quality inventory coverage previously depended on uncovered-count tolerances and wrapper drift;
1. oversized guides stayed in policy only because filename-based doc-size exemptions remained
   tracked; and
1. the repository already uses same-named section folders as the canonical split pattern for large
   docs.

The implementation must retire those waivers without creating unstable links or parallel proof
surfaces.

______________________________________________________________________

## Decisions

1. Compatibility wrapper checks count as covered only when their canonical proof entrypoints are
   already covered.
1. Real operator-facing `scripts/run/` entrypoints are exposed through tracked justfile recipes
   instead of inventory allowlists.
1. Oversized guides split into same-named companion pages; the parent doc keeps the stable anchor
   surface and points readers to the extracted sections.
1. Tracked doc-size filename exemptions retire once the parent guides fall below the hard threshold.
1. Derived artifacts (`quality_tooling_inventory`, doc auto blocks) are regenerated instead of
   patched by hand.
1. Governance-kernel proof commands declared in `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml` count as covered only when
   `scripts.run.run_universal_gate` is already reachable from tracked proof surfaces.

______________________________________________________________________

## Verification

- `pytest --no-cov tests/unit/scripts/test_generate_quality_tool_inventory.py`
- `python -m scripts.generate.generate_quality_tool_inventory`
- `python -m scripts.checks.check_quality_tooling_inventory`
- `python -m scripts.checks.check_doc_size`
- `python -m scripts.run.run_doc_checks_fast docs/architecture/framework-overview.md docs/guides/usage/README.md docs/guides/usage/migration-guide.md docs/guides/usage/migration-guide/best-practices-and-troubleshooting.md docs/guides/usage/application-patterns.md docs/guides/usage/application-patterns/system-spec-and-pipeline-patterns.md docs/guides/data-platform/README.md docs/guides/data-platform/quant-platform-blueprint.md docs/guides/data-platform/appendix.md docs/guides/data-platform/appendix/operational-templates-and-matrices.md`
- `python -m scripts.run.run_policy --mode full`
