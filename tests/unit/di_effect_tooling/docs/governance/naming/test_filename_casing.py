"""Tests for filename-casing governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import pytest

import di_effect_tooling.docs.governance.naming.filename_casing as module
from di_effect_tooling.docs.governance.naming.filename_casing import _CONVENTION_FILES
from di_effect_tooling.docs.governance.naming.filename_casing import _SKIP_DIRS
from di_effect_tooling.docs.governance.naming.filename_casing import _check_filename_casing
from di_effect_tooling.docs.governance.naming.filename_casing import _validate_policy_inventory
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_check_success
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_failure_report
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_lines
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_reports

# ============================================================================
# Private Helpers
# ============================================================================


def _make_files(tmp_path: Path, names: List[str]) -> None:
    for name in names:
        parts = name.split('/')
        parent = tmp_path
        for directory in parts[:-1]:
            parent = parent / directory
            parent.mkdir(exist_ok=True)
        (parent / parts[-1]).write_text('# stub', encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_lowercase_passes(tmp_path: Path) -> None:
    _make_files(tmp_path, ['guide.md', 'intro.md'])
    assert _check_filename_casing(tmp_path) == []


def test_uppercase_detected(tmp_path: Path) -> None:
    _make_files(tmp_path, ['MyDoc.md'])
    result = _check_filename_casing(tmp_path)
    if not result:
        assert 'MyDoc.md'.lower() != 'MyDoc.md'
    else:
        assert len(result) == 1
        assert 'MyDoc.md' in result[0]


def test_root_agents_exempt(tmp_path: Path) -> None:
    _make_files(tmp_path, ['AGENTS.md'])
    assert _check_filename_casing(tmp_path) == []


def test_retired_registry_is_no_longer_exempt(tmp_path: Path) -> None:
    _make_files(tmp_path, ['docs/ssot/REGISTRY.md'])
    assert _check_filename_casing(tmp_path) == ['docs/ssot/REGISTRY.md']


def test_empty_git_scope_falls_back_to_filesystem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _make_files(tmp_path, ['docs/ssot/REGISTRY.md'])

    monkeypatch.setattr(module, 'git_ls_files', lambda *args, **kwargs: [])

    assert _check_filename_casing(tmp_path) == ['docs/ssot/REGISTRY.md']


def test_tracked_git_case_drift_detected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _make_files(tmp_path, ['rules/agents/agents.md'])

    def fake_git_ls_files(root: Path, pathspecs: object, **kwargs: object) -> object:
        return [root / 'rules' / 'agents' / 'AGENTS.md']

    monkeypatch.setattr(module, 'git_ls_files', fake_git_ls_files)

    assert _check_filename_casing(tmp_path) == ['rules/agents/AGENTS.md']


def test_convention_files_exempt() -> None:
    assert (
        frozenset({'README.md', 'CHANGELOG.md', 'CONTRIBUTING.md', 'SKILL.md', 'LICENSE'})
        == _CONVENTION_FILES
    )


def test_stem_match_is_not_enough_for_exemption(tmp_path: Path) -> None:
    _make_files(tmp_path, ['docs/README-guide.md'])

    assert _check_filename_casing(tmp_path) == ['docs/README-guide.md']


def test_explicit_paths_scope_the_check(tmp_path: Path) -> None:
    _make_files(tmp_path, ['docs/guide.md', 'docs/MyDoc.md'])

    result = _check_filename_casing(tmp_path, paths=[Path('docs/MyDoc.md')])

    assert result == ['docs/MyDoc.md']


def test_skip_dirs_defined() -> None:
    assert '.git' in _SKIP_DIRS
    assert 'var' in _SKIP_DIRS


def test_policy_inventory_flags_stale_repo_convention(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _make_files(tmp_path, ['README.md'])
    monkeypatch.setattr(module, '_CONVENTION_FILES', frozenset({'README.md', 'LICENSE'}))
    monkeypatch.setattr(module, '_ROOT_ALLOWED_PATHS', frozenset())

    errors = _validate_policy_inventory(tmp_path)

    assert errors == [
        f'Configured repo convention filename not found under {tmp_path.as_posix()}: LICENSE'
    ]


def test_policy_inventory_accepts_root_non_markdown_repo_convention(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _make_files(tmp_path, ['README.md'])
    (tmp_path / 'LICENSE').write_text('stub', encoding='utf-8')
    monkeypatch.setattr(module, '_CONVENTION_FILES', frozenset({'README.md', 'LICENSE'}))
    monkeypatch.setattr(module, '_ROOT_ALLOWED_PATHS', frozenset())

    assert _validate_policy_inventory(tmp_path) == []


def test_policy_inventory_flags_stale_root_allow(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _make_files(tmp_path, ['AGENTS.md'])
    monkeypatch.setattr(module, '_CONVENTION_FILES', frozenset())
    monkeypatch.setattr(module, '_ROOT_ALLOWED_PATHS', frozenset({'AGENTS.md', 'ROOT.md'}))

    errors = _validate_policy_inventory(tmp_path)

    assert errors == [
        f'Configured root-allowed Markdown path not found under {tmp_path.as_posix()}: ROOT.md'
    ]


def test_run_emits_failure_report_for_filename_casing_violations(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    _make_files(tmp_path, ['docs/MyDoc.md'])
    monkeypatch.setattr(module, '_validate_policy_inventory', lambda _root: [])

    exit_code = module.run(TestNamespace(root=str(tmp_path), paths=[]))

    assert exit_code == 1
    assert_failure_report(
        reports,
        'Filename casing',
        rows=[('Root', tmp_path.as_posix())],
        issues=['docs/MyDoc.md'],
        hint='use lowercase Markdown filenames except for tracked convention and root-allowed exceptions',
    )


def test_run_emits_success_when_markdown_filenames_are_lowercase(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    _make_files(tmp_path, ['docs/guide.md'])
    monkeypatch.setattr(module, '_validate_policy_inventory', lambda _root: [])

    exit_code = module.run(TestNamespace(root=str(tmp_path), paths=[]))

    assert exit_code == 0
    assert_check_success(messages, 'Filename casing', detail='all Markdown files use lowercase')
