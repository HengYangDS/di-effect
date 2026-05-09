"""Tests for di_effect_tooling.repo.artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS

# ============================================================================
# Tests
# ============================================================================


def test_docs_artifact_root_is_canonical() -> None:
    assert DOCS_ARTIFACTS.root == 'var/artifacts/docs'


def test_docs_root_paths_use_root_prefix() -> None:
    assert DOCS_ARTIFACTS.html_dir.startswith(DOCS_ARTIFACTS.root + '/')
    assert DOCS_ARTIFACTS.linkcheck_dir.startswith(DOCS_ARTIFACTS.root + '/')
    assert DOCS_ARTIFACTS.metrics_json.startswith(DOCS_ARTIFACTS.root + '/')
    assert DOCS_ARTIFACTS.guidelines_full_markdown.startswith(DOCS_ARTIFACTS.root + '/')


def test_mermaid_paths_are_grouped_under_mermaid_root() -> None:
    assert DOCS_ARTIFACTS.mermaid_dir.startswith(DOCS_ARTIFACTS.root + '/')
    assert DOCS_ARTIFACTS.mermaid_layout_compare_dir.startswith(DOCS_ARTIFACTS.mermaid_dir + '/')


def test_diagram_design_paths_are_grouped_under_diagram_design_root() -> None:
    assert DOCS_ARTIFACTS.diagram_design_agentic_pipeline_report_json.startswith(
        DOCS_ARTIFACTS.diagram_design_dir + '/'
    )
    assert DOCS_ARTIFACTS.planning_archive_candidate_queue_dry_run_policy_json.startswith(
        DOCS_ARTIFACTS.root + '/'
    )
