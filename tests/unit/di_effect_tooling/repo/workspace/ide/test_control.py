"""Tests for workspace IDE settings control."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import List

import pytest

import di_effect_tooling.repo.workspace.ide.control as module

# ============================================================================
# Private Helpers
# ============================================================================


def _write_template(root: Path) -> None:
    template = root / '.config' / 'ide' / 'pycharm'
    template.mkdir(parents=True)
    (template / 'vcs.xml').write_text('<project />\n', encoding='utf-8')
    (template / 'pyProjectModel.xml').write_text(
        '<project><component name="PyProjectModelSettings" /></project>\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_sync_template_refreshes_git_index_after_apply(tmp_path: Path) -> None:
    _write_template(tmp_path)
    calls: List[List[str]] = []

    def _run_git(_root: Path, args: List[str]) -> subprocess.CompletedProcess:
        calls.append(args)
        return subprocess.CompletedProcess(['git', *args], 1)

    result = module._sync_template(  # noqa: SLF001
        tmp_path,
        ide_dir='.idea',
        check=False,
        refresh_git_index=True,
        run_git_fn=_run_git,
    )

    assert result == 0
    assert calls == [['update-index', '--refresh']]
    assert (tmp_path / '.idea' / 'vcs.xml').read_text(encoding='utf-8') == '<project />\n'
    assert (tmp_path / '.idea' / 'pyProjectModel.xml').read_text(encoding='utf-8') == (
        '<project><component name="PyProjectModelSettings" /></project>\n'
    )


def test_sync_template_check_does_not_refresh_git_index(tmp_path: Path) -> None:
    _write_template(tmp_path)
    calls: List[List[str]] = []

    def _run_git(_root: Path, args: List[str]) -> subprocess.CompletedProcess:
        calls.append(args)
        return subprocess.CompletedProcess(['git', *args], 0)

    result = module._sync_template(  # noqa: SLF001
        tmp_path,
        ide_dir='.idea',
        check=True,
        refresh_git_index=True,
        run_git_fn=_run_git,
    )

    assert result == 1
    assert calls == []


def test_refresh_git_index_reports_unexpected_git_failure(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    def _run_git(_root: Path, args: List[str]) -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(['git', *args], 128, stderr='not a repository')

    module._refresh_git_index(tmp_path, run_git_fn=_run_git)  # noqa: SLF001

    assert 'Git index refresh skipped: not a repository' in caplog.text


def test_sync_template_apply_removes_generated_pyproject_modules(tmp_path: Path) -> None:
    _write_template(tmp_path)
    generated = tmp_path / '.idea' / 'di-effect-tooling.iml'
    generated.parent.mkdir(parents=True)
    generated.write_text('<module external.system.id="pyproject.toml" />\n', encoding='utf-8')

    result = module._sync_template(  # noqa: SLF001
        tmp_path,
        ide_dir='.idea',
        check=False,
        refresh_git_index=False,
    )

    assert result == 0
    assert not generated.exists()


def test_sync_template_check_reports_generated_pyproject_modules(tmp_path: Path) -> None:
    _write_template(tmp_path)
    target = tmp_path / '.idea'
    target.mkdir()
    (target / 'vcs.xml').write_text('<project />\n', encoding='utf-8')
    (target / 'pyProjectModel.xml').write_text(
        '<project><component name="PyProjectModelSettings" /></project>\n',
        encoding='utf-8',
    )
    generated = target / 'di-effect-tooling.iml'
    generated.write_text('<module external.system.id="pyproject.toml" />\n', encoding='utf-8')

    result = module._sync_template(  # noqa: SLF001
        tmp_path,
        ide_dir='.idea',
        check=True,
        refresh_git_index=False,
    )

    assert result == 1
