"""Test doc impact analysis checker.

Responsibility: Verify check_doc_impact detects stale affected docs.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no git calls (mocked); no repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import Dict
from typing import Optional
from unittest.mock import patch

from scripts.docs.check_doc_impact import _check_doc_impact

# ============================================================================
# Helpers
# ============================================================================


def _setup(
    tmp_path: Path,
    change_content: str,
    doc_files: Optional[Dict[str, str]] = None,
):
    """Create change file + optional doc files."""
    root = tmp_path
    changes = root / 'openspec' / 'changes' / 'test-change'
    changes.mkdir(parents=True)
    (changes / 'proposal.md').write_text(change_content, encoding='utf-8')
    if doc_files:
        for rel, content in doc_files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding='utf-8')
    return root


# ============================================================================
# Tests
# ============================================================================


def test_no_affected_ids_passes(tmp_path: Path):
    root = _setup(tmp_path, '# Change\nNo affected docs.\n')
    violations = _check_doc_impact(root=root)
    assert violations == []


def test_affected_doc_updated_passes(tmp_path: Path):
    root = _setup(
        tmp_path,
        '---\naffected_doc_ids: ["docs/guide.md"]\n---\n# Change\n',
        {'docs/guide.md': '# Guide\n'},
    )
    with patch(
        'scripts.docs.check_doc_impact._git_last_modified',
        side_effect=lambda p, r: date(2026, 3, 25) if 'guide' in p else date(2026, 3, 20),
    ):
        violations = _check_doc_impact(root=root)
    assert violations == []


def test_affected_doc_stale_reports_violation(tmp_path: Path):
    root = _setup(
        tmp_path,
        '---\naffected_doc_ids: ["docs/old.md"]\n---\n# Change\n',
        {'docs/old.md': '# Old\n'},
    )
    with patch(
        'scripts.docs.check_doc_impact._git_last_modified',
        side_effect=lambda p, r: date(2026, 1, 1) if 'old' in p else date(2026, 3, 20),
    ):
        violations = _check_doc_impact(root=root)
    assert len(violations) == 1
    assert 'old.md' in violations[0]


def test_affected_doc_not_found_reports_violation(tmp_path: Path):
    root = _setup(
        tmp_path,
        '---\naffected_doc_ids: ["docs/missing.md"]\n---\n# Change\n',
    )
    with patch(
        'scripts.docs.check_doc_impact._git_last_modified',
        return_value=date(2026, 3, 20),
    ):
        violations = _check_doc_impact(root=root)
    assert len(violations) == 1
    assert 'not found' in violations[0]
