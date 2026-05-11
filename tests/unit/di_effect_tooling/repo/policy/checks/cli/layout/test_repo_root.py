"""Tests for the package-owned repo-root layout CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.policy.checks.cli.layout.checks as module
import di_effect_tooling.repo.policy.checks.surfaces.layout.repo_root as surface_module
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import patch_declared_check

# ============================================================================
# Tests
# ============================================================================


def _report_module() -> object:
    return SimpleNamespace(main=module.REPO_ROOT_CHECK)


def _patch_repo_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    patch_declared_check(
        monkeypatch,
        module,
        'REPO_ROOT_CHECK',
        entrypoint_attr='repo_root_main',
        resolve_root=lambda: tmp_path,
    )


def test_collect_root_entries_splits_directories_and_files(tmp_path: Path) -> None:
    docs_path = tmp_path / 'docs' / 'guide.md'
    readme_path = tmp_path / 'README.md'

    observed_dirs, observed_files = surface_module.collect_repo_root_entries(
        tmp_path,
        [docs_path, readme_path],
    )

    assert observed_dirs == ['docs']
    assert observed_files == ['README.md']


def test_main_emits_failure_report_for_unexpected_root_entries(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    rogue_dir_file = tmp_path / 'rogue' / 'note.md'
    rogue_file = tmp_path / 'rogue.txt'
    docs_file = tmp_path / 'docs' / 'guide.md'

    _patch_repo_root(monkeypatch, tmp_path)
    monkeypatch.setattr(surface_module, 'REPO_ROOT_REQUIRED_ENTRYPOINT_READMES', ())
    monkeypatch.setattr(
        surface_module,
        'git_visible_repo_paths',
        lambda _root: [docs_file, rogue_dir_file, rogue_file],
    )

    exit_code = module.repo_root_main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        _report_module(),
        ['dir: rogue', 'file: rogue.txt'],
        issue_title='Unexpected entries',
    )


def test_main_emits_failure_report_when_git_listing_is_unavailable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)

    _patch_repo_root(monkeypatch, tmp_path)
    monkeypatch.setattr(surface_module, 'REPO_ROOT_REQUIRED_ENTRYPOINT_READMES', ())
    monkeypatch.setattr(surface_module, 'git_visible_repo_paths', lambda _root: None)

    exit_code = module.repo_root_main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        _report_module(),
        ['unable to resolve git-visible repository files'],
        issue_title='Unexpected entries',
    )


def test_main_emits_success_when_root_layout_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    docs_file = tmp_path / 'docs' / 'guide.md'
    readme_file = tmp_path / 'README.md'
    aiassistant_rule = tmp_path / '.aiassistant' / 'rules' / 'README.md'
    docs_readme = tmp_path / 'docs' / 'README.md'

    docs_readme.parent.mkdir(parents=True, exist_ok=True)
    docs_readme.write_text('# Docs\n', encoding='utf-8')

    _patch_repo_root(monkeypatch, tmp_path)
    monkeypatch.setattr(
        surface_module,
        'REPO_ROOT_REQUIRED_ENTRYPOINT_READMES',
        ('docs/README.md',),
    )
    monkeypatch.setattr(
        surface_module,
        'git_visible_repo_paths',
        lambda _root: [docs_file, readme_file, aiassistant_rule],
    )

    exit_code = module.repo_root_main([])

    assert exit_code == 0
    assert messages == ['Repo root layout passed.']


def test_main_emits_failure_report_for_missing_entrypoint_readmes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    docs_file = tmp_path / 'docs' / 'guide.md'
    readme_file = tmp_path / 'README.md'

    _patch_repo_root(monkeypatch, tmp_path)
    monkeypatch.setattr(
        surface_module,
        'REPO_ROOT_REQUIRED_ENTRYPOINT_READMES',
        ('docs/README.md', 'system/README.md'),
    )
    monkeypatch.setattr(
        surface_module,
        'git_visible_repo_paths',
        lambda _root: [docs_file, readme_file],
    )

    exit_code = module.repo_root_main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        _report_module(),
        [
            'entrypoint-readme: docs/README.md',
            'entrypoint-readme: system/README.md',
        ],
        issue_title='Unexpected entries',
    )
