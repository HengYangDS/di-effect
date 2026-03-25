"""Tests for check_openspec_change_completeness gate."""

from pathlib import Path
from typing import Optional
from typing import Tuple
from unittest.mock import patch

from scripts.checks.check_openspec_change_completeness import REQUIRED_ARTIFACTS
from scripts.checks.check_openspec_change_completeness import _active_change_folders
from scripts.checks.check_openspec_change_completeness import _check_folder
from scripts.checks.check_openspec_change_completeness import main

# ============================================================================
# Helpers
# ============================================================================


def _change_folder(tmp_path: Path, name: str = 'my-change') -> Path:
    folder = tmp_path / 'openspec' / 'changes' / name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_spec(tmp_path: Path, capability: str = 'quality') -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Live Spec\n\n## Purpose\nLive capability.\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'design.md',
        '# Boundary\n\n## Role\nx\n\n## Primary Invariant\nx\n\n## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... |\n'
        '| --- | --- | --- |\n'
        '| `proof-baseline` | x | y |\n\n'
        '## Excludes\nx\n\n## Promotion Guidance\nx\n\n## Merge Guidance\nx\n',
    )


def _write_delta_spec(folder: Path, capability: str = 'quality') -> None:
    _write(
        folder / 'specs' / capability / 'spec.md',
        '# Delta\n\n## ADDED Requirements\n\n'
        '### Requirement: Demo\nThe system MUST change behavior.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )


def _write_proposal(
    path: Path,
    *,
    new: Tuple[str, ...] = (),
    modified: Tuple[str, ...] = ('quality',),
    new_metadata: str = 'primary invariant=demo top-level concern; reason=demo routing',
    modified_metadata: str = (
        'primary invariant=demo proof behavior; via=proof-baseline; change=demo requirement update'
    ),
) -> None:
    lines = [
        '# Proposal: Demo Change',
        '',
        '## Why',
        '',
        'Need a governed change.',
        '',
        '## What Changes',
        '',
        '- Update OpenSpec surfaces.',
        '',
        '## Capabilities',
        '',
        '### New Capabilities',
    ]
    if new:
        for capability in new:
            lines.append(f'- `{capability}`: {new_metadata}')
    else:
        lines.append('None.')
    lines.extend(['', '### Modified Capabilities'])
    if modified:
        for capability in modified:
            lines.append(f'- `{capability}`: {modified_metadata}')
    else:
        lines.append('None.')
    lines.extend(['', '## Impact', '', '- Docs and checks.'])
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _write_active_tasks(
    path: Path,
    *,
    checked: int = 1,
    total: int = 2,
    state: str = 'ready-for-implementation',
    progress_done: Optional[int] = None,
    progress_total: Optional[int] = None,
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
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')
    (folder / 'design.md').write_text('# Design')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert errors == []
    assert warnings == []


def test_check_folder_missing_tasks(tmp_path: Path) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert len(errors) == 1
    assert 'tasks.md' in errors[0]
    assert len(warnings) == 1


def test_check_folder_missing_specs(tmp_path: Path) -> None:
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md')

    errors, warnings = _check_folder(folder)
    assert any('missing required spec delta' in error for error in errors)
    assert len(warnings) == 1


def test_check_folder_fails_when_tasks_progress_drifts(tmp_path: Path) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md', checked=1, total=2, progress_done=2, progress_total=2)
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert any('does not match checklist 1/2' in error for error in errors)
    assert len(warnings) == 1


def test_check_folder_fails_when_all_tasks_are_complete(tmp_path: Path) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md', checked=2, total=2, state='implemented')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert any(
        'archive the change with `python -m scripts.maintenance.archive_openspec_change '
        'my-change --yes`' in error
        for error in errors
    )
    assert len(warnings) == 1


def test_check_folder_fails_when_tasks_state_is_archived(tmp_path: Path) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md')
    _write_active_tasks(folder / 'tasks.md', state='archived')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert any('must not declare archived state' in error for error in errors)
    assert len(warnings) == 1


def test_check_folder_fails_when_delta_capability_not_declared_in_proposal(tmp_path: Path) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', modified=('governance',))
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert any('delta capability `quality` is not declared' in error for error in errors)
    assert len(warnings) == 1


def test_check_folder_fails_when_new_capability_lacks_design(tmp_path: Path) -> None:
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', new=('new-capability',), modified=())
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'new-capability')

    errors, warnings = _check_folder(folder)
    assert any(
        'design.md is required when introducing new capabilities' in error for error in errors
    )
    assert warnings == []


def test_check_folder_fails_when_modified_capability_missing_live_spec(tmp_path: Path) -> None:
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(folder / 'proposal.md', modified=('quality',))
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert any(
        'proposal marks unknown capability `quality` as modified' in error for error in errors
    )
    assert len(warnings) == 1


def test_check_folder_fails_when_modified_capability_lacks_primary_invariant(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(
        folder / 'proposal.md',
        modified=('quality',),
        modified_metadata='via=proof-baseline; change=demo requirement update',
    )
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert any('missing `primary invariant=` metadata' in error for error in errors)
    assert len(warnings) == 1


def test_check_folder_fails_when_modified_capability_lacks_via_metadata(tmp_path: Path) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(
        folder / 'proposal.md',
        modified=('quality',),
        modified_metadata='primary invariant=demo proof behavior; change=demo requirement update',
    )
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert any('missing `via=` sub-capability metadata' in error for error in errors)
    assert len(warnings) == 1


def test_check_folder_fails_when_modified_capability_via_is_not_live_registry_entry(
    tmp_path: Path,
) -> None:
    _write_live_spec(tmp_path, 'quality')
    folder = _change_folder(tmp_path)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(
        folder / 'proposal.md',
        modified=('quality',),
        modified_metadata='primary invariant=demo proof behavior; via=unknown-route; change=demo requirement update',
    )
    _write_active_tasks(folder / 'tasks.md')
    _write_delta_spec(folder, 'quality')

    errors, warnings = _check_folder(folder)
    assert any('routes via unknown sub-capability `unknown-route`' in error for error in errors)
    assert len(warnings) == 1


# ============================================================================
# main
# ============================================================================


def test_main_passes_when_all_complete(tmp_path: Path) -> None:
    _write_live_spec(tmp_path, 'quality')
    change_a = _change_folder(tmp_path, 'change-a')
    (change_a / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(change_a / 'proposal.md')
    _write_active_tasks(change_a / 'tasks.md')
    _write_delta_spec(change_a, 'quality')

    with patch(
        'scripts.checks.check_openspec_change_completeness.repo_root',
        return_value=tmp_path,
    ):
        rc = main()

    assert rc == 0


def test_main_fails_when_missing_required(tmp_path: Path) -> None:
    change_a = _change_folder(tmp_path, 'change-a')
    (change_a / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    _write_proposal(change_a / 'proposal.md')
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
