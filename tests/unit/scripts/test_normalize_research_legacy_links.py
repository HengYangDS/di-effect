"""Tests for scripts.maintenance.normalize_research_legacy_links."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.control_plane import load_redirect_entries
from di_effect_tooling.docs.control_plane import resolve_redirect_target
from scripts.maintenance.normalize_research_legacy_links import DOC_REDIRECTS_PATH
from scripts.maintenance.normalize_research_legacy_links import EXPLICIT_REPO_MAPPINGS
from scripts.maintenance.normalize_research_legacy_links import ROOT
from scripts.maintenance.normalize_research_legacy_links import _build_research_link_mappings
from scripts.maintenance.normalize_research_legacy_links import _normalize_research_legacy_links
from scripts.maintenance.normalize_research_legacy_links import _rewrite_research_legacy_links

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_rewrites_vendor_links_from_legacy_bucket_context(tmp_path: Path) -> None:
    root = tmp_path
    _write(root / 'docs/studies/README.md', '# Research\n')
    _write(root / 'docs/studies/vendors/dolphindb/README.md', '# DolphinDB\n')
    _write(root / 'docs/studies/vendors/dolphindb/executive-summary.md', '# Executive\n')
    _write(
        root / 'docs/studies/vendors/dolphindb/fit-assessment-readme.md',
        '\n'.join(
            [
                '# Fit Assessment',
                '',
                '| Doc |',
                '| --- |',
                '| [assessment.md](assessment.md) |',
                '| [compatibility_risks.md](compatibility_risks.md) |',
                '',
                '- [Executive](../executive_summary.md)',
                '- [POC](../02_poc_planning/README.md)',
                '- [Research](../../../README.md)',
                '',
            ]
        ),
    )
    _write(root / 'docs/studies/vendors/dolphindb/fit-assessment-assessment.md', '# Assess\n')
    _write(
        root / 'docs/studies/vendors/dolphindb/fit-assessment-compatibility-risks.md',
        '# Risks\n',
    )
    _write(
        root / 'docs/studies/vendors/dolphindb/poc-planning-readme.md',
        '# POC\n',
    )

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    rewritten = _rewrite_research_legacy_links(
        (root / 'docs/studies/vendors/dolphindb/fit-assessment-readme.md').read_text('utf-8'),
        current_file=root / 'docs/studies/vendors/dolphindb/fit-assessment-readme.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
    )

    assert '(fit-assessment-assessment.md)' in rewritten
    assert '(fit-assessment-compatibility-risks.md)' in rewritten
    assert '(executive-summary.md)' in rewritten
    assert '(poc-planning-readme.md)' in rewritten
    assert '(../../README.md)' in rewritten


def test_rewrites_collection_index_and_root_alias_paths(tmp_path: Path) -> None:
    root = tmp_path
    _write(
        root / 'docs/studies/README.md',
        '\n'.join(
            [
                '# Research',
                '',
                '- [Platform](platform/README.md)',
                '- [Vendors](vendors/README.md)',
                '- [Executive](vendors/dolphindb/executive_summary.md)',
                '',
            ]
        ),
    )
    _write(root / 'docs/studies/platform/index.md', '# Platform Index\n')
    _write(root / 'docs/studies/vendors/index.md', '# Vendors Index\n')
    _write(root / 'docs/studies/vendors/dolphindb/executive-summary.md', '# Executive\n')
    _write(root / 'docs/studies/vendors/dolphindb/README.md', '# DolphinDB\n')

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    rewritten = _rewrite_research_legacy_links(
        (root / 'docs/studies/README.md').read_text('utf-8'),
        current_file=root / 'docs/studies/README.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
    )

    assert '(platform/index.md)' in rewritten
    assert '(vendors/index.md)' in rewritten
    assert '(vendors/dolphindb/executive-summary.md)' in rewritten


def test_rewrites_governance_duplicate_prefix_buckets(tmp_path: Path) -> None:
    root = tmp_path
    _write(root / 'docs/studies/README.md', '# Research\n')
    _write(root / 'docs/studies/platform/governance/README.md', '# Governance\n')
    _write(
        root / 'docs/studies/platform/governance/advanced-readme.md',
        '\n'.join(
            [
                '# Advanced',
                '',
                '- [backtest_traceability](backtest_traceability.md)',
                '',
            ]
        ),
    )
    _write(
        root / 'docs/studies/platform/governance/advanced-readme-alt.md',
        '\n'.join(
            [
                '# Advanced Governance',
                '',
                '- [incident_response](incident_response.md)',
                '- [parent](../README.md)',
                '',
            ]
        ),
    )
    _write(
        root / 'docs/studies/platform/governance/advanced-backtest-traceability.md',
        '# Backtest\n',
    )
    _write(
        root / 'docs/studies/platform/governance/advanced-incident-response.md',
        '# Incident\n',
    )

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    rewritten = _rewrite_research_legacy_links(
        (root / 'docs/studies/platform/governance/advanced-readme-alt.md').read_text('utf-8'),
        current_file=root / 'docs/studies/platform/governance/advanced-readme-alt.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
    )

    assert '(advanced-incident-response.md)' in rewritten
    assert '(README.md)' in rewritten


def test_strips_excess_parent_segments_for_repo_local_links(tmp_path: Path) -> None:
    root = tmp_path
    _write(root / 'docs/guides/design/design-style-guide.md', '# Design\\n')
    _write(root / 'docs/adr/templates/adr-template.md', '# ADR Template\\n')
    _write(root / 'rules/guidelines/context_rationale.md', '# Context Rationale\\n')
    _write(root / 'docs/operations/blueprint/README.md', '# Blueprint\\n')

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)

    design_rewritten = _rewrite_research_legacy_links(
        '\\n'.join(
            [
                '# Design',
                '',
                '- [ADR](../../../adr/templates/adr-template.md)',
                '- [Context](../../../../rules/guidelines/context_rationale.md#code-standards)',
                '',
            ]
        ),
        current_file=root / 'docs/guides/design/design-style-guide.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
    )
    reference_rewritten = _rewrite_research_legacy_links(
        '\\n'.join(
            [
                '# Reference',
                '',
                '- [Blueprint](../../../operations/blueprint/README.md)',
                '',
            ]
        ),
        current_file=root / 'docs/guides/reference/README.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
    )

    assert '(../../adr/templates/adr-template.md)' in design_rewritten
    assert '(../../../rules/guidelines/context_rationale.md#code-standards)' in design_rewritten
    assert '(../../operations/blueprint/README.md)' in reference_rewritten


def test_rewrites_design_split_docs_and_ecosystem_numbered_paths(tmp_path: Path) -> None:
    root = tmp_path
    _write(
        root / 'docs/_meta/redirects.toml',
        '\n'.join(
            [
                '[[redirects]]',
                'from = "guides/design/01_DESIGN_STYLE_GUIDE/"',
                'to = "guides/design/design-style-guide.md"',
                'match = "prefix"',
                '',
            ]
        ),
    )
    _write(root / 'docs/guides/design/design-style-guide.md', '# Design\\n')
    _write(root / 'docs/planning/ecosystem/eco-001-ecosystem-plan.md', '# E1\\n')
    _write(root / 'docs/planning/ecosystem/eco-002-ssot-alignment-checklist.md', '# E2\\n')
    _write(root / 'docs/planning/ecosystem/eco-003-closed-loop-checklist.md', '# E3\\n')
    _write(
        root / 'docs/planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md', '# E4\\n'
    )
    _write(
        root / 'docs/planning/ecosystem/archive/enterprise-agentic-master-execution-plan.md',
        '# Archive Plan\\n',
    )
    _write(
        root / 'docs/planning/ecosystem/archive/authority-lock-gitlab-single-master-plan.md',
        '# Archive Authority\\n',
    )

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    redirect_entries = load_redirect_entries(root / DOC_REDIRECTS_PATH)

    design_rewritten = _rewrite_research_legacy_links(
        '\\n'.join(
            [
                '# Design',
                '',
                '- [Page Layout](01_DESIGN_STYLE_GUIDE/02_1_PAGE_LAYOUT.md#page-layout)',
                '- [FAQ](11_9_FAQ.md#faq)',
                '',
            ]
        ),
        current_file=root / 'docs/guides/design/design-style-guide.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
        redirect_entries=redirect_entries,
        repo_root=root,
    )
    planning_rewritten = _rewrite_research_legacy_links(
        '\\n'.join(
            [
                '# Planning',
                '',
                '- [Prev](01-ecosystem-plan.md)',
                '- [Next](03-closed-loop-checklist.md)',
                '- [Archive Plan](archive/07-enterprise-agentic-master-execution-plan.md)',
                '- [Archive Authority](archive/10-authority-lock-gitlab-single-master-plan.md)',
                '',
            ]
        ),
        current_file=root / 'docs/planning/ecosystem/eco-002-ssot-alignment-checklist.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
        redirect_entries=redirect_entries,
        repo_root=root,
    )

    assert '(design-style-guide.md#page-layout)' in design_rewritten
    assert '(design-style-guide.md#faq)' in design_rewritten
    assert '(eco-001-ecosystem-plan.md)' in planning_rewritten
    assert '(eco-003-closed-loop-checklist.md)' in planning_rewritten
    assert '(archive/enterprise-agentic-master-execution-plan.md)' in planning_rewritten
    assert '(archive/authority-lock-gitlab-single-master-plan.md)' in planning_rewritten


def test_rewrites_semantic_retired_canonical_paths(tmp_path: Path) -> None:
    root = tmp_path
    _write(root / 'README.md', '# Root\n')
    _write(
        root / 'docs/_meta/redirects.toml',
        '\n'.join(
            [
                '[[redirects]]',
                'from = "operations/blueprint/bp-001-current-state-full-picture-plain-language.md"',
                'to = "operations/blueprint/bp-001-repository-mechanism-landscape.md"',
                '',
                '[[redirects]]',
                'from = "operations/blueprint/bp-002-target-end-state-perfect-design.md"',
                'to = "operations/blueprint/bp-002-local-first-pluggable-architecture.md"',
                '',
                '[[redirects]]',
                'from = "planning/ecosystem/eco-004-full-picture-progress.md"',
                'to = "planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md"',
                '',
                '[[redirects]]',
                'from = "planning/ecosystem/ecosystem-plan/alignment-with-final-design-ssot.md"',
                'to = "planning/ecosystem/ecosystem-plan/design-ssot-alignment.md"',
                '',
                '[[redirects]]',
                'from = "operations/blueprint/bp-016-p8-final-acceptance-and-baseline-freeze.md"',
                'to = "operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md"',
                '',
                '[[redirects]]',
                'from = "adr/reports/adr-audit-report/aar-021-target-end-state-final-design.md"',
                'to = "adr/reports/adr-audit-report/aar-021-target-architecture.md"',
                '',
                '[[redirects]]',
                'from = "adr/reports/adr-audit-report/aar-028-post-029-adrs-current.md"',
                'to = "adr/reports/adr-audit-report/aar-028-post-029-adr-snapshot.md"',
                '',
                '[[redirects]]',
                'from = "adr/reports/adr-audit-report/aar-029-final-adr-shape-current.md"',
                'to = "adr/reports/adr-audit-report/aar-029-adr-set-shape-snapshot.md"',
                '',
            ]
        ),
    )
    _write(
        root / 'docs/operations/blueprint/bp-001-repository-mechanism-landscape.md',
        '# Blueprint 1\n',
    )
    _write(
        root / 'docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md',
        '# Blueprint 2\n',
    )
    _write(
        root / 'docs/planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md',
        '# Planning 4\n',
    )
    _write(
        root / 'docs/planning/ecosystem/ecosystem-plan/design-ssot-alignment.md',
        '# Alignment\n',
    )
    _write(
        root / 'docs/operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md',
        '# Blueprint 16\n',
    )
    _write(
        root / 'docs/adr/reports/adr-audit-report/aar-021-target-architecture.md',
        '# AAR 21\n',
    )
    _write(
        root / 'docs/adr/reports/adr-audit-report/aar-028-post-029-adr-snapshot.md',
        '# AAR 28\n',
    )
    _write(
        root / 'docs/adr/reports/adr-audit-report/aar-029-adr-set-shape-snapshot.md',
        '# AAR 29\n',
    )

    readme = root / 'README.md'
    readme.write_text(
        '\n'.join(
            [
                '# Links',
                '',
                '- [B1](docs/operations/blueprint/bp-001-current-state-full-picture-plain-language.md)',
                '- [B2](docs/operations/blueprint/bp-002-target-end-state-perfect-design.md)',
                '- [E4](docs/planning/ecosystem/eco-004-full-picture-progress.md)',
                '- [Alignment](docs/planning/ecosystem/ecosystem-plan/alignment-with-final-design-ssot.md)',
                '- [B16](docs/operations/blueprint/bp-016-p8-final-acceptance-and-baseline-freeze.md)',
                '- [A21](docs/adr/reports/adr-audit-report/aar-021-target-end-state-final-design.md)',
                '- [A28](docs/adr/reports/adr-audit-report/aar-028-post-029-adrs-current.md)',
                '- [A29](docs/adr/reports/adr-audit-report/aar-029-final-adr-shape-current.md)',
                '',
            ]
        ),
        encoding='utf-8',
    )
    changed = _normalize_research_legacy_links(root, [readme])
    assert changed == [readme.resolve()]
    rewritten = readme.read_text(encoding='utf-8')

    assert '(docs/operations/blueprint/bp-001-repository-mechanism-landscape.md)' in rewritten
    assert '(docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md)' in rewritten
    assert '(docs/planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md)' in rewritten
    assert '(docs/planning/ecosystem/ecosystem-plan/design-ssot-alignment.md)' in rewritten
    assert (
        '(docs/operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md)' in rewritten
    )
    assert '(docs/adr/reports/adr-audit-report/aar-021-target-architecture.md)' in rewritten
    assert '(docs/adr/reports/adr-audit-report/aar-028-post-029-adr-snapshot.md)' in rewritten
    assert '(docs/adr/reports/adr-audit-report/aar-029-adr-set-shape-snapshot.md)' in rewritten


def test_explicit_repo_mappings_do_not_duplicate_control_plane_redirects() -> None:
    redirects = load_redirect_entries(ROOT / DOC_REDIRECTS_PATH)
    duplicated_sources = {
        old_rel
        for old_rel, _actual_rel in EXPLICIT_REPO_MAPPINGS
        if old_rel.startswith('docs/')
        and resolve_redirect_target(old_rel[len('docs/') :], redirects) != old_rel[len('docs/') :]
    }

    assert not duplicated_sources


def test_rewrites_prefix_redirects_from_control_plane_ssot(tmp_path: Path) -> None:
    root = tmp_path
    current = root / 'docs/guides/design/legacy-links.md'
    _write(
        root / 'docs/_meta/redirects.toml',
        '\n'.join(
            [
                '[[redirects]]',
                'from = "guides/design/01_DESIGN_STYLE_GUIDE/"',
                'to = "guides/design/design-style-guide.md"',
                'match = "prefix"',
                '',
            ]
        ),
    )
    _write(root / 'docs/guides/design/design-style-guide.md', '# Design\n')
    _write(
        current,
        '\n'.join(
            [
                '# Legacy',
                '',
                '- [Page Layout](01_DESIGN_STYLE_GUIDE/02_1_PAGE_LAYOUT.md#page-layout)',
                '',
            ]
        ),
    )

    changed = _normalize_research_legacy_links(root, [current])
    assert changed == [current.resolve()]
    rewritten = current.read_text(encoding='utf-8')

    assert '(design-style-guide.md#page-layout)' in rewritten


def test_ignores_protocol_relative_urls(tmp_path: Path) -> None:
    root = tmp_path
    _write(root / 'docs/guides/reference/repo-layout.md', '# Repo Layout\\n')

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    rewritten = _rewrite_research_legacy_links(
        '- [OpenSpec Customization](//github.com/Fission-AI/OpenSpec/blob/main/docs/customization.md)\\n',
        current_file=root / 'docs/guides/reference/repo-layout.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
    )

    assert (
        rewritten
        == '- [OpenSpec Customization](//github.com/Fission-AI/OpenSpec/blob/main/docs/customization.md)\\n'
    )
