"""Tests for OpenSpec changed-surface owner."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.surface.changed as changed_module

# ============================================================================
# Private Helpers
# ============================================================================


def _mkdir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


# ============================================================================
# Tests
# ============================================================================


def test_normalize_changed_paths_normalizes_slashes_and_dot_prefixes() -> None:
    normalized = changed_module.normalize_changed_paths(
        (
            '.\\packages\\demo.py',
            './openspec\\changes\\demo\\proposal.md',
            '',
            'openspec/specs/openspec-validation/spec.md',
        )
    )

    assert normalized == (
        'packages/demo.py',
        'openspec/changes/demo/proposal.md',
        'openspec/specs/openspec-validation/spec.md',
    )


def test_active_and_archived_change_dirs_split_direct_children(tmp_path: Path) -> None:
    active = _mkdir(tmp_path / 'openspec' / 'changes' / 'demo')
    archived = _mkdir(tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-27-demo')
    (tmp_path / 'openspec' / 'changes' / 'README.md').write_text('# Changes\n', encoding='utf-8')

    assert changed_module.active_change_dirs(tmp_path) == (active,)
    assert changed_module.archived_change_dirs(tmp_path) == (archived,)


def test_active_change_dir_for_path_skips_archive_and_control_docs(tmp_path: Path) -> None:
    folder = _mkdir(tmp_path / 'openspec' / 'changes' / 'demo')

    assert (
        changed_module.active_change_dir_for_path(tmp_path, 'openspec/changes/demo/tasks.md')
        == folder
    )
    assert (
        changed_module.active_change_dir_for_path(
            tmp_path, 'openspec/changes/archive/demo/tasks.md'
        )
        is None
    )
    assert changed_module.active_change_dir_for_path(tmp_path, 'openspec/changes/README.md') is None


def test_changed_active_change_dirs_collects_unique_nested_change_folders(tmp_path: Path) -> None:
    alpha = _mkdir(tmp_path / 'openspec' / 'changes' / 'alpha')
    beta = _mkdir(tmp_path / 'openspec' / 'changes' / 'beta')

    folders = changed_module.changed_active_change_dirs(
        tmp_path,
        (
            './openspec/changes/alpha/proposal.md',
            'openspec\\changes\\alpha\\specs\\openspec-validation\\spec.md',
            'openspec/changes/beta/tasks.md',
            'openspec/changes/archive/old/proposal.md',
        ),
    )

    assert folders == (alpha, beta)


def test_classify_changed_surface_derives_touch_flags_and_change_dirs(tmp_path: Path) -> None:
    folder = _mkdir(tmp_path / 'openspec' / 'changes' / 'demo')

    surface = changed_module.classify_changed_surface(
        tmp_path,
        (
            '.\\packages\\demo.py',
            'tests/unit/test_demo.py',
            'openspec/changes/demo/specs/openspec-validation/spec.md',
        ),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/', 'tests/'),
        ignored_prefixes=('tests/',),
    )

    assert surface.normalized_paths == (
        'packages/demo.py',
        'tests/unit/test_demo.py',
        'openspec/changes/demo/specs/openspec-validation/spec.md',
    )
    assert surface.spec_touched is True
    assert surface.code_touched is True
    assert surface.active_change_dirs == (folder,)


def test_classify_changed_surface_respects_ignored_code_prefixes(tmp_path: Path) -> None:
    surface = changed_module.classify_changed_surface(
        tmp_path,
        (
            'tests/unit/test_demo.py',
            'openspec/specs/openspec-validation/spec.md',
        ),
        spec_prefixes=('openspec/specs/', 'openspec/changes/'),
        code_prefixes=('packages/', 'tests/'),
        ignored_prefixes=('tests/',),
    )

    assert surface.spec_touched is True
    assert surface.code_touched is False
    assert surface.active_change_dirs == ()


def test_infer_repo_root_from_change_dir_handles_repo_and_test_shapes(tmp_path: Path) -> None:
    folder = _mkdir(tmp_path / 'openspec' / 'changes' / 'demo')
    detached = _mkdir(tmp_path / 'demo-change')

    assert changed_module.infer_repo_root_from_change_dir(folder) == tmp_path
    assert changed_module.infer_repo_root_from_change_dir(detached) == tmp_path
