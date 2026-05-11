"""Tests for DocOS impacted-document validation runtime."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_tooling.docs.docos.checks.impact import check_doc_impact

# ============================================================================
# Private Helpers
# ============================================================================


def _setup(
    tmp_path: Path,
    change_content: str,
    doc_files: Optional[Dict[str, str]] = None,
) -> Path:
    """Create one change file plus optional affected-doc files."""
    root = tmp_path
    changes_dir = root / 'openspec' / 'changes' / 'test-change'
    changes_dir.mkdir(parents=True)
    (changes_dir / 'proposal.md').write_text(change_content, encoding='utf-8')
    if doc_files:
        for rel_path, content in doc_files.items():
            path = root / rel_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8')
    return root


# ============================================================================
# Tests
# ============================================================================


def test_no_affected_ids_passes(tmp_path: Path) -> None:
    root = _setup(tmp_path, '# Change\nNo affected docs.\n')

    summary = check_doc_impact(root=root)

    assert summary == {'checked': 0, 'violations': []}


def test_affected_doc_updated_passes(tmp_path: Path) -> None:
    root = _setup(
        tmp_path,
        '---\naffected_doc_ids: ["docs/guide.md"]\n---\n# Change\n',
        {'docs/guide.md': '# Guide\n'},
    )

    summary = check_doc_impact(
        root=root,
        last_modified_resolver=lambda path, _root: (
            date(2026, 3, 25) if 'guide' in path else date(2026, 3, 20)
        ),
    )

    assert summary == {'checked': 1, 'violations': []}


def test_affected_doc_stale_reports_violation(tmp_path: Path) -> None:
    root = _setup(
        tmp_path,
        '---\naffected_doc_ids: ["docs/old.md"]\n---\n# Change\n',
        {'docs/old.md': '# Old\n'},
    )

    summary = check_doc_impact(
        root=root,
        last_modified_resolver=lambda path, _root: (
            date(2026, 1, 1) if 'old' in path else date(2026, 3, 20)
        ),
    )

    assert summary['checked'] == 1
    assert len(summary['violations']) == 1
    assert 'old.md' in summary['violations'][0]


def test_affected_doc_not_found_reports_violation(tmp_path: Path) -> None:
    root = _setup(
        tmp_path,
        '---\naffected_doc_ids: ["docs/missing.md"]\n---\n# Change\n',
    )

    summary = check_doc_impact(
        root=root,
        last_modified_resolver=lambda _path, _root: date(2026, 3, 20),
    )

    assert summary['checked'] == 1
    assert len(summary['violations']) == 1
    assert 'not found' in summary['violations'][0]
