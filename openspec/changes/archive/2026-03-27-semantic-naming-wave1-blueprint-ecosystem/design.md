# Design: Semantic naming wave 1 retirement

______________________________________________________________________

## Context

The repository already has a faithfulness-first naming policy and exception-liveness enforcement,
but four live SSOT documents still carried legacy names:

- `bp-001-current-state-full-picture-plain-language.md`
- `bp-002-target-end-state-perfect-design.md`
- `eco-004-full-picture-progress.md`
- `alignment-with-final-design-ssot.md`

Those names were not passive debt. They remained in current execution chains, planning indexes,
registry views, cutover scripts, and normalization tooling. That creates three systemic problems:

1. Live SSOT continues teaching misleading naming patterns even after the policy exists.
1. Maintainers defer renames because path identity is split across filesystem paths, DocOS registry
   rows, generated catalog views, redirects, and hard-coded references.
1. Exceptions become sticky because there was no defined atomic retirement procedure once a live
   path was finally renamed.

Wave 1 addresses the highest-value live exceptions first and turns that retirement sequence into a
reusable mechanism.

______________________________________________________________________

## Decisions

### Rename only live canonical documents with clear stable replacements

Wave 1 targets live SSOT surfaces that still act as current authority, not frozen archives. The
replacement names were chosen from the stable object each document governs:

- repository mechanism landscape;
- local-first pluggable architecture;
- architecture map and progress ledger; and
- design SSOT alignment.

This removes rhetorical wording from current truth without rewriting historical evidence bundles in
the same wave.

### Preserve document identity through registry-first migration

`docs/_meta/registry.toml` is patched before regeneration so the four renamed documents keep their
existing Doc IDs. The rename is therefore path migration, not document identity churn.

### Treat redirects as compatibility bridges, not current truth

Retired paths receive explicit redirect entries for the compatibility window. Active docs, scripts,
and tests still update their direct references to the new canonical paths in the same change. This
keeps current truth faithful while preserving compatibility for stale inbound links.

### Retire waivers only after references and generators converge

The four exception entries are removed from `.config/tooling/repo/semantic_naming.toml` only after
the canonical titles, registry rows, redirects, generated views, and direct references all point to
the new paths. This keeps the exception inventory a live debt ledger instead of a delayed cleanup
queue.

### Teach normalization tooling about retired canonical paths

`scripts/maintenance/normalize_research_legacy_links.py` now rewrites the retired canonical paths
to the new paths. That mechanism reduces the recurrence surface because repo-local link cleanup can
auto-converge when older references reappear in documentation maintenance.

______________________________________________________________________

## Validation

- `python -m scripts.docs.generate_ssot_views --source filesystem`
- `python -m scripts.docs.generate_docos_artifacts`
- `python -m scripts.checks.check_non_semantic_naming`
- `python -m scripts.checks.check_doc_naming`
- `python -m scripts.checks.check_doc_filename_casing`
- `python -m scripts.docs.generate_ssot_views --source filesystem --check`
- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_semantic_naming_policy.py tests/unit/scripts/test_normalize_research_legacy_links.py`
- `openspec validate --changes`
