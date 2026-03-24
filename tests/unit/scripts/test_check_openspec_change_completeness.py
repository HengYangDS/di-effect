"""Tests for check_openspec_change_completeness gate."""

from pathlib import Path
from unittest.mock import patch

from scripts.checks.check_openspec_change_completeness import REQUIRED_ARTIFACTS
from scripts.checks.check_openspec_change_completeness import _active_change_folders
from scripts.checks.check_openspec_change_completeness import _check_folder
from scripts.checks.check_openspec_change_completeness import main

# ============================================================================
# Helpers
# ============================================================================


def _write_active_tasks(
    path: Path,
    *,
    checked: int = 1,
    total: int = 2,
    state: str = 'ready-for-implementation',
    progress_done: int | None = None,
    progress_total: int | None = None,
) -> None:
    lines = [
        '# Tasks: Demo Change',
        '',
        '## Status',
        '',
        f'- State: {state}',
        f'- Progress: {checked if progress_done is None else progress_done}/{total if progress_total is None else progress_total} completed',
        '- Last Updated: 2026-03-24',
        '',
        '## 1. Work',
        '',
    ]
    for index in range(total):
        mark = 'x' if index < checked else ' '
        lines.append(f'- [{mark}] 1.{index + 1} Item {index + 1}')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


# ============================================================================
# _active_change_folders
# ============================================================================


def test_active_change_folders_returns_dirs_only(tmp_path: Path) -> None:
    changes = tmp_path / 'openspec' / 'changes'
    changes.mkdir(parents=True)
    (changes / 'my-change').mkdir()
    (changes / 'README.md').write_text('# readme')
    (changes / 'archive').mkdir()
    (changes / 'archive' / 'old-change').mkdir()

    with patch(
        'scripts.checks.check_openspec_change_completeness.repo_root',
        return_value=tmp_path,
    ):
        folders = _active_change_folders(tmp_path)

    names = [folder.name for folder in folders]
    assert 'my-change' in names
    assert 'archive' not in names
    assert 'README.md' not in names


def test_active_change_folders_empty_when_no_dir(tmp_path: Path) -> None:
    folders = _active_change_folders(tmp_path)
    assert folders == []


# ============================================================================
# _check_folder
# ============================================================================


def test_check_folder_complete(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')
    _write_active_tasks(folder / 'tasks.md')
    (folder / 'design.md').write_text('# Design')
    specs = folder / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n\n## ADDED Requirements\n')

    errors, warnings = _check_folder(folder)
    assert errors == []
    assert warnings == []


def test_check_folder_missing_tasks(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')
    specs = folder / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'tasks.md' in errors[0]
    assert len(warnings) == 1  # design.md advisory


def test_check_folder_missing_proposal(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_active_tasks(folder / 'tasks.md')
    specs = folder / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    errors, _warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'proposal.md' in errors[0]


def test_check_folder_missing_all(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()

    errors, _warnings = _check_folder(folder)
    assert len(errors) == 4


def test_check_folder_missing_openspec_yaml(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / 'proposal.md').write_text('# Proposal')
    _write_active_tasks(folder / 'tasks.md')
    specs = folder / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    errors, _warnings = _check_folder(folder)
    assert len(errors) == 1
    assert '.openspec.yaml' in errors[0]


def test_check_folder_design_advisory(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')
    _write_active_tasks(folder / 'tasks.md')
    specs = folder / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    errors, warnings = _check_folder(folder)
    assert errors == []
    assert len(warnings) == 1
    assert 'design.md' in warnings[0]


def test_check_folder_missing_specs(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')
    _write_active_tasks(folder / 'tasks.md')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'missing required spec delta' in errors[0]
    assert len(warnings) == 1


def test_check_folder_fails_when_tasks_progress_drifts(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')
    _write_active_tasks(folder / 'tasks.md', checked=1, total=2, progress_done=2, progress_total=2)
    specs = folder / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'does not match checklist 1/2' in errors[0]
    assert len(warnings) == 1


def test_check_folder_fails_when_all_tasks_are_complete(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')
    _write_active_tasks(folder / 'tasks.md', checked=2, total=2, state='implemented')
    specs = folder / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'archive the change with `openspec archive my-change --yes`' in errors[0]
    assert len(warnings) == 1


def test_check_folder_fails_when_tasks_state_is_archived(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')
    _write_active_tasks(folder / 'tasks.md', state='archived')
    specs = folder / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'must not declare archived state' in errors[0]
    assert len(warnings) == 1


# ============================================================================
# main
# ============================================================================


def test_main_passes_when_all_complete(tmp_path: Path) -> None:
    changes = tmp_path / 'openspec' / 'changes'
    changes.mkdir(parents=True)
    change_a = changes / 'change-a'
    change_a.mkdir()
    (change_a / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (change_a / 'proposal.md').write_text('# Proposal')
    _write_active_tasks(change_a / 'tasks.md')
    specs = change_a / 'specs' / 'quality'
    specs.mkdir(parents=True)
    (specs / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    with patch(
        'scripts.checks.check_openspec_change_completeness.repo_root',
        return_value=tmp_path,
    ):
        rc = main()

    assert rc == 0


def test_main_fails_when_missing_required(tmp_path: Path) -> None:
    changes = tmp_path / 'openspec' / 'changes'
    changes.mkdir(parents=True)
    change_a = changes / 'change-a'
    change_a.mkdir()
    (change_a / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (change_a / 'proposal.md').write_text('# Proposal')
    # No tasks.md

    with patch(
        'scripts.checks.check_openspec_change_completeness.repo_root',
        return_value=tmp_path,
    ):
        rc = main()

    assert rc == 1


def test_main_returns_zero_when_no_folders(tmp_path: Path) -> None:
    changes = tmp_path / 'openspec' / 'changes'
    changes.mkdir(parents=True)

    with patch(
        'scripts.checks.check_openspec_change_completeness.repo_root',
        return_value=tmp_path,
    ):
        rc = main()

    assert rc == 0


def test_required_artifacts_tuple() -> None:
    assert '.openspec.yaml' in REQUIRED_ARTIFACTS
    assert 'proposal.md' in REQUIRED_ARTIFACTS
    assert 'tasks.md' in REQUIRED_ARTIFACTS
