"""Tests for check_openspec_change_completeness gate."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.checks.check_openspec_change_completeness import (
    REQUIRED_ARTIFACTS,
    _active_change_folders,
    _check_folder,
    main,
)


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

    names = [f.name for f in folders]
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
    (folder / 'tasks.md').write_text('# Tasks')
    (folder / 'design.md').write_text('# Design')

    errors, warnings = _check_folder(folder)
    assert errors == []
    assert warnings == []


def test_check_folder_missing_tasks(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'tasks.md' in errors[0]
    assert len(warnings) == 1  # design.md advisory


def test_check_folder_missing_proposal(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'tasks.md').write_text('# Tasks')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'proposal.md' in errors[0]


def test_check_folder_missing_all(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()

    errors, warnings = _check_folder(folder)
    assert len(errors) == 3


def test_check_folder_missing_openspec_yaml(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / 'proposal.md').write_text('# Proposal')
    (folder / 'tasks.md').write_text('# Tasks')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert '.openspec.yaml' in errors[0]


def test_check_folder_design_advisory(tmp_path: Path) -> None:
    folder = tmp_path / 'my-change'
    folder.mkdir()
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal')
    (folder / 'tasks.md').write_text('# Tasks')

    errors, warnings = _check_folder(folder)
    assert errors == []
    assert len(warnings) == 1
    assert 'design.md' in warnings[0]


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
    (change_a / 'tasks.md').write_text('# Tasks')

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
