# Design: Stabilize tracked generated doc metadata and lifecycle routing

______________________________________________________________________

## Context

The repository already treats generated documentation as a governed surface, not a scratch output.
That means two constraints apply at the same time:

1. generated blocks must be deterministic enough to survive commit and CI validation; and
1. architecture guide splits must preserve navigation and object identity instead of just clearing a
   line-count warning.

The previous `status_metrics` contract violated the first constraint by storing the checkout's
current Git `HEAD` in a tracked document. Several other tracked generated views violated the same
constraint by storing render-time dates and timestamps in committed Markdown. The lifecycle guide
violated the second by mixing compilation/cache material with runtime lifecycle diagnostics in one
oversized authored surface.

______________________________________________________________________

## Decisions

1. Keep tracked generated Markdown commit-stable: do not store render-time dates, timestamps, or
   checkout-specific Git state in committed docs.
1. Keep tracked status auto blocks commit-stable: store retained report identity (`status`, `end`,
   `report commit`, `report dirty`) but do not store checkout-specific `HEAD`.
1. Treat report-versus-checkout freshness as a review-time concern, not a persisted artifact field.
1. Split the lifecycle guide on the actual semantic boundary:
   compilation/cache stays in the original document and runtime lifecycle diagnostics move to a new
   companion guide.
1. Keep the original lifecycle path as the routing entrypoint so existing links and reading order do
   not collapse.
1. Refresh registry and architecture index surfaces in the same change so the split is visible to
   both humans and generated inventories.
1. Keep governed root-domain docs explicit in taxonomy when they participate in registry projections,
   so the human-readable registry and machine registry expose the same document set.
1. Add explicit check-mode gates for RepoOS compiled views and DocOS machine artifacts, and run those
   checks in both changed-scope policy execution and fast doc checks.
1. Render tracked DocOS JSON artifacts in the repository's canonical JSON form so pre-commit
   normalization cannot rewrite generated control-plane output after a successful check.

______________________________________________________________________

## Rejected Alternatives

- Keep writing `current HEAD` into the auto block:
  rejected because a tracked file cannot reliably store a self-referential checkout value without
  immediate post-commit drift.
- Keep writing render-time dates or timestamps into tracked generated Markdown:
  rejected because those values encode generator execution time, not governed content, and therefore
  create false drift by design.
- Raise documentation size thresholds again:
  rejected because the problem here was mixed subject matter, not an undersized threshold.
- Split the lifecycle guide by line count only:
  rejected because that would preserve the navigation problem while merely moving text around.

______________________________________________________________________

## Verification

- `python -m scripts.maintenance.update_doc_auto_blocks`
- `python -m scripts.docs.generate_health_report`
- `python -m scripts.docs.generate_docos_artifacts --check`
- `python -m scripts.generate.generate_governance_mapping`
- `python -m scripts.generate.generate_quality_tool_inventory`
- `python -m scripts.generate.generate_repo_ontology_view --check`
- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_docs_catalog.py tests/unit/di_effect_tooling/test_docs_manifest.py tests/unit/scripts/test_generate_docos_artifacts.py tests/unit/scripts/test_run_doc_checks_fast.py`
- `python -m pytest --no-cov tests/unit/scripts/test_update_doc_auto_blocks.py`
- `python -m pytest --no-cov tests/unit/scripts/test_generate_health_report.py tests/unit/scripts/test_generate_governance_mapping.py tests/unit/scripts/test_generate_quality_tool_inventory.py tests/unit/scripts/test_generate_repo_ontology_view.py tests/unit/di_effect_tooling/test_quality_tool_inventory_markdown.py`
- `ruff check scripts/maintenance/update_doc_auto_blocks.py tests/unit/scripts/test_update_doc_auto_blocks.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.checks.check_ssot_metadata --all --warn-only`
