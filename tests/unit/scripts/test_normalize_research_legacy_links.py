"""Tests for scripts.maintenance.normalize_research_legacy_links."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance.normalize_research_legacy_links import _build_research_link_mappings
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
    _write(root / 'docs/research/README.md', '# Research\n')
    _write(root / 'docs/research/vendors/dolphindb/README.md', '# DolphinDB\n')
    _write(root / 'docs/research/vendors/dolphindb/executive-summary.md', '# Executive\n')
    _write(
        root / 'docs/research/vendors/dolphindb/fit-assessment-readme.md',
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
    _write(root / 'docs/research/vendors/dolphindb/fit-assessment-assessment.md', '# Assess\n')
    _write(
        root / 'docs/research/vendors/dolphindb/fit-assessment-compatibility-risks.md',
        '# Risks\n',
    )
    _write(
        root / 'docs/research/vendors/dolphindb/poc-planning-readme.md',
        '# POC\n',
    )

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    rewritten = _rewrite_research_legacy_links(
        (root / 'docs/research/vendors/dolphindb/fit-assessment-readme.md').read_text('utf-8'),
        current_file=root / 'docs/research/vendors/dolphindb/fit-assessment-readme.md',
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
        root / 'docs/research/README.md',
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
    _write(root / 'docs/research/platform/index.md', '# Platform Index\n')
    _write(root / 'docs/research/vendors/index.md', '# Vendors Index\n')
    _write(root / 'docs/research/vendors/dolphindb/executive-summary.md', '# Executive\n')
    _write(root / 'docs/research/vendors/dolphindb/README.md', '# DolphinDB\n')

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    rewritten = _rewrite_research_legacy_links(
        (root / 'docs/research/README.md').read_text('utf-8'),
        current_file=root / 'docs/research/README.md',
        legacy_to_actual=legacy_to_actual,
        actual_to_legacy=actual_to_legacy,
    )

    assert '(platform/index.md)' in rewritten
    assert '(vendors/index.md)' in rewritten
    assert '(vendors/dolphindb/executive-summary.md)' in rewritten


def test_rewrites_governance_duplicate_prefix_buckets(tmp_path: Path) -> None:
    root = tmp_path
    _write(root / 'docs/research/README.md', '# Research\n')
    _write(root / 'docs/research/platform/governance/README.md', '# Governance\n')
    _write(
        root / 'docs/research/platform/governance/advanced-readme.md',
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
        root / 'docs/research/platform/governance/advanced-readme-alt.md',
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
        root / 'docs/research/platform/governance/advanced-backtest-traceability.md',
        '# Backtest\n',
    )
    _write(
        root / 'docs/research/platform/governance/advanced-incident-response.md',
        '# Incident\n',
    )

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    rewritten = _rewrite_research_legacy_links(
        (root / 'docs/research/platform/governance/advanced-readme-alt.md').read_text('utf-8'),
        current_file=root / 'docs/research/platform/governance/advanced-readme-alt.md',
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
    _write(root / 'docs/guides/design/design-style-guide.md', '# Design\\n')
    _write(root / 'docs/planning/ecosystem/eco-001-ecosystem-plan.md', '# E1\\n')
    _write(root / 'docs/planning/ecosystem/eco-002-ssot-alignment-checklist.md', '# E2\\n')
    _write(root / 'docs/planning/ecosystem/eco-003-closed-loop-checklist.md', '# E3\\n')
    _write(root / 'docs/planning/ecosystem/eco-004-full-picture-progress.md', '# E4\\n')
    _write(
        root / 'docs/planning/ecosystem/archive/enterprise-agentic-master-execution-plan.md',
        '# Archive Plan\\n',
    )
    _write(
        root / 'docs/planning/ecosystem/archive/authority-lock-gitlab-single-master-plan.md',
        '# Archive Authority\\n',
    )

    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)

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
    )

    assert '(design-style-guide.md#page-layout)' in design_rewritten
    assert '(design-style-guide.md#faq)' in design_rewritten
    assert '(eco-001-ecosystem-plan.md)' in planning_rewritten
    assert '(eco-003-closed-loop-checklist.md)' in planning_rewritten
    assert '(archive/enterprise-agentic-master-execution-plan.md)' in planning_rewritten
    assert '(archive/authority-lock-gitlab-single-master-plan.md)' in planning_rewritten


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
