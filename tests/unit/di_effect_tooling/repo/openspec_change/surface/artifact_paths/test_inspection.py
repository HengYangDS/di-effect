"""Tests for OpenSpec artifact-path inspection helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.surface.artifact_paths.inspection as inspection_module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_noncanonical_marker_and_bucket_layout(tmp_path: Path) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    bucket = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    bucket.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'noncanonical path openspec/changes/active/demo/proposal.md\n',
        encoding='utf-8',
    )

    issues = inspection_module.collect_issues(tmp_path, [doc_path])

    assert any('openspec/changes/active/' in issue for issue in issues)
    assert any('noncanonical OpenSpec archive bucket layout' in issue for issue in issues)
