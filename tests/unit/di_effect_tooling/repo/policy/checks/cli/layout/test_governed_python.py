"""Tests for governed Python coverage helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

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


def test_run_projects_cyclopts_payload_to_changed_scope_args(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def _fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, '_run_governed_python_check', _fake_run)

    exit_code = module.run(changed_only=True, base='origin/dev', head='HEAD')

    assert exit_code == 0
    assert len(captured) == 1
    args = captured[0]
    assert args.changed_only is True
    assert args.base == 'origin/dev'
    assert args.head == 'HEAD'
    assert args.paths == ()
