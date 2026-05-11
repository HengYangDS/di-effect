"""Tests for governed Python coverage helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.layout.python.governed_python as module

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, content: str = '"""sample."""\n') -> None:
    """Write one test file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_ungoverned_python_files_reports_files_outside_schema(
    tmp_path: Path,
) -> None:
    governed = tmp_path / 'pkg' / 'owned.py'
    ungoverned = tmp_path / 'loose.py'
    _write(governed)
    _write(ungoverned)

    issues = module._collect_ungoverned_python_files(  # noqa: SLF001
        tmp_path,
        {'targets': [{'paths': ['pkg/**/*.py'], 'context': 'library'}]},
        targets=[governed, ungoverned],
    )

    assert issues == ['loose.py']
