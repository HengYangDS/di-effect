"""Tests for scripts.maintenance.rebalance_docs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import rebalance_docs

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_has_parent_aggregate_detects_extracted_section(tmp_path: Path):
    root = tmp_path
    _write(root / 'guides' / 'section.md', '# Section\n')
    leaf = _write(root / 'guides' / 'section' / 'part.md', '# Part\n\nx\n')
    assert rebalance_docs._has_parent_aggregate(leaf, root)  # noqa: SLF001


def test_collect_findings_skips_merge_when_parent_aggregate_exists(tmp_path: Path):
    root = tmp_path
    _write(root / 'guides' / 'section.md', '# Section\n')
    leaf = _write(root / 'guides' / 'section' / 'part.md', '# Part\n\nx\n')

    findings = rebalance_docs._collect_findings(  # noqa: SLF001
        [leaf],
        root=root,
        min_lines=40,
        min_chars=1200,
        max_merge_headings=2,
        max_lines=500,
        max_depth=6,
        exclude_glob=[],
    )
    assert findings == []


def test_collect_findings_reports_merge_without_parent_aggregate(tmp_path: Path):
    root = tmp_path
    leaf = _write(root / 'guides' / 'section' / 'part.md', '# Part\n\nx\n')

    findings = rebalance_docs._collect_findings(  # noqa: SLF001
        [leaf],
        root=root,
        min_lines=40,
        min_chars=1200,
        max_merge_headings=2,
        max_lines=500,
        max_depth=6,
        exclude_glob=[],
    )
    assert len(findings) == 1
    assert findings[0]['kind'] == 'merge_candidate'


def test_collect_findings_respects_exclude_glob(tmp_path: Path):
    root = tmp_path
    leaf = _write(root / 'REGISTRY.md', '# Registry\n\nx\n')

    findings = rebalance_docs._collect_findings(  # noqa: SLF001
        [leaf],
        root=root,
        min_lines=40,
        min_chars=1200,
        max_merge_headings=2,
        max_lines=500,
        max_depth=6,
        exclude_glob=['REGISTRY.md'],
    )
    assert findings == []
