# Proposal: Stabilize tracked generated doc metadata and lifecycle routing

## Why

Two documentation-governance surfaces had started to work against each other.

- `status_metrics` stored the checkout's current Git `HEAD` inside a tracked auto block. That makes
  the generated text self-referential and guarantees post-commit drift.
- multiple tracked generated Markdown views (`governance_mapping`, `quality_tooling_inventory`, and
  `health-report`) stored render-time wall-clock metadata, which creates false drift even when the
  governed content is otherwise unchanged.
- `docs/architecture/lifecycle-and-diagnostics.md` had grown into a mixed guide that combined
  compilation and cache behavior with runtime lifecycle diagnostics, which weakened navigation and
  made size governance noisy instead of informative.

The repository needs tracked generated docs to stay stable after commit, and it needs the
architecture guide split to follow a real semantic boundary rather than a mechanical line cut.

______________________________________________________________________

## What Changes

- make `status_metrics` emit only commit-stable retained report fields in tracked docs and move any
  checkout-versus-report comparison back to review time instead of storing it in the artifact
- remove render-time timestamps and dates from tracked generated Markdown views and stop drift checks
  from silently ignoring those volatile lines
- split the lifecycle architecture guide into a compilation-and-cache entrypoint plus a runtime
  companion document while keeping the original path as the routing entrypoint
- register governed root-domain generated views explicitly in taxonomy and registry projections so
  human-readable registry surfaces expose the same document set as machine control planes
- add explicit check-mode gates for RepoOS compiled views and DocOS machine artifacts, and front-load
  those checks into fast doc checks and policy execution
- refresh architecture indexes, registry projections, generated artifacts, and appendix links so both
  the split docs and the generated governance surfaces stay aligned

Out of scope:

- changing documentation size thresholds
- redesigning retained test report storage
- rewriting the runtime guidance beyond the semantic split and routing cleanup

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=tracked generated Markdown views and generated status summaries MUST
  remain commit-stable and MUST NOT store render-time wall-clock metadata or checkout-specific
  `HEAD` values inside tracked docs; facet:lifecycle=authoring,validation; facet:surface=docs,cli;
  facet:consumer=human,agent; facet:authority=repo-local
- `document-lifecycle`: change=oversized governed architecture guides MAY split into companion docs
  only when the original path remains a routing entrypoint and registry/index surfaces refresh in
  the same change; facet:lifecycle=authoring,validation; facet:surface=docs,registry;
  facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- `docs/_meta/registry.toml`
- `docs/_meta/taxonomy.toml`
- `docs/_meta/health-report.md`
- `.config/tooling/docs/governance.toml`
- `docs/architecture/README.md`
- `docs/architecture/framework-overview.md`
- `docs/architecture/lifecycle-and-diagnostics-health-checks.md`
- `docs/architecture/lifecycle-and-diagnostics-runtime.md`
- `docs/architecture/lifecycle-and-diagnostics.md`
- `docs/_generated/governance_mapping.md`
- `docs/_generated/quality_tooling_inventory.md`
- `docs/_generated/repo_ontology_summary.md`
- `docs/_meta/agent_manifest.json`
- `docs/_meta/catalog.json`
- `docs/guides/reference/documentation-style-guide.md`
- `docs/operations/registry-guide.md`
- `openspec/changes/stabilize-doc-status-auto-blocks/`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_markdown.py`
- `packages/di-effect-tooling/src/di_effect_tooling/docs/catalog.py`
- `packages/di-effect-tooling/src/di_effect_tooling/docs/manifest.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology.py`
- `scripts/docs/generate_docos_artifacts.py`
- `scripts/maintenance/update_doc_auto_blocks.py`
- `scripts/docs/generate_health_report.py`
- `scripts/generate/generate_governance_mapping.py`
- `scripts/generate/generate_quality_tool_inventory.py`
- `scripts/generate/generate_repo_ontology_view.py`
- `scripts/run/policy/step_catalog.py`
- `scripts/run/run_doc_checks_fast.py`
- `tests/unit/di_effect_tooling/test_quality_tool_inventory_markdown.py`
- `tests/unit/di_effect_cli/test_run_policy.py`
- `tests/unit/scripts/test_check_doc_freshness_policy.py`
- `tests/unit/scripts/test_generate_docos_artifacts.py`
- `tests/unit/scripts/test_generate_governance_mapping.py`
- `tests/unit/scripts/test_generate_health_report.py`
- `tests/unit/scripts/test_generate_quality_tool_inventory.py`
- `tests/unit/scripts/test_generate_repo_ontology_view.py`
- `tests/unit/scripts/test_run_doc_checks_fast.py`
- `tests/unit/scripts/test_run_policy_steps_contracts.py`
- `tests/unit/scripts/test_run_policy_steps_scope.py`
- `tests/unit/scripts/test_update_doc_auto_blocks.py`
