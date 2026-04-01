"""Tests for scripts.checks.check_repo_root_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_repo_root_layout as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_root_entries_splits_directories_and_files(tmp_path: Path):
    docs_path = tmp_path / 'docs' / 'guide.md'
    readme_path = tmp_path / 'README.md'

    observed_dirs, observed_files = module._collect_root_entries(  # noqa: SLF001
        tmp_path,
        [docs_path, readme_path],
    )

    assert observed_dirs == ['docs']
    assert observed_files == ['README.md']


def test_main_emits_failure_report_for_unexpected_root_entries(monkeypatch, tmp_path: Path):
    reports = []
    rogue_dir_file = tmp_path / 'rogue' / 'note.md'
    rogue_file = tmp_path / 'rogue.txt'
    docs_file = tmp_path / 'docs' / 'guide.md'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_git_visible_paths',
        lambda _root: [docs_file, rogue_dir_file, rogue_file],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Repo root layout',
        issues=['dir: rogue', 'file: rogue.txt'],
        hint=(
            'register approved root entries in '
            '`.config/tooling/repo/repo_root_layout.toml` and sync '
            '`docs/guides/reference/repo-layout.md` before introducing them'
        ),
        issue_title='Unexpected entries',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'


def test_main_emits_failure_report_when_git_listing_is_unavailable(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_git_visible_paths', lambda _root: None)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Repo root layout',
        issues=['unable to resolve git-visible repository files'],
        hint=(
            'register approved root entries in '
            '`.config/tooling/repo/repo_root_layout.toml` and sync '
            '`docs/guides/reference/repo-layout.md` before introducing them'
        ),
        issue_title='Unexpected entries',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'


def test_main_emits_success_when_root_layout_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    docs_file = tmp_path / 'docs' / 'guide.md'
    readme_file = tmp_path / 'README.md'
    aiassistant_rule = tmp_path / '.aiassistant' / 'rules' / 'README.md'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_git_visible_paths',
        lambda _root: [docs_file, readme_file, aiassistant_rule],
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Repo root layout passed.']
