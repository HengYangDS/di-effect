"""Tests for scoped target-file helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.python.target_files as module
from tests._factories import capture_write_text_path

# ============================================================================
# Tests
# ============================================================================


def test_write_scoped_targets_file_uses_write_text_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'write_text_path',
        capture_write_text_path(captured, content_key='payload', coerce_path=True),
    )

    path = module.write_scoped_targets_file(
        tmp_path,
        label='Docstr Coverage',
        targets=['packages/a.py', '', 'packages/b.py'],
    )

    assert path == module.SCOPED_TARGETS_DIR / 'docstr_coverage.txt'
    assert captured == {
        'path': tmp_path / module.SCOPED_TARGETS_DIR / 'docstr_coverage.txt',
        'payload': 'packages/a.py\npackages/b.py\n',
        'kwargs': {'encoding': 'utf-8'},
    }


def test_merge_scoped_target_paths_skips_missing_scoped_file_entries(
    tmp_path: Path,
) -> None:
    targets_file = tmp_path / module.SCOPED_TARGETS_DIR / 'ruff.txt'
    direct_path = Path('packages/direct.py')
    missing_direct_path = Path('packages/missing_direct.py')
    scoped_path = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/scoped.py')
    (tmp_path / direct_path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / direct_path).write_text('VALUE = 1\n', encoding='utf-8')
    (tmp_path / scoped_path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / scoped_path).write_text('VALUE = 2\n', encoding='utf-8')
    targets_file.parent.mkdir(parents=True, exist_ok=True)
    targets_file.write_text(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/scoped.py\npackages/di-effect-tooling/src/di_effect_tooling/repo/commands/missing_scoped.py\n',
        encoding='utf-8',
    )
    merged = module.merge_scoped_target_paths(
        [direct_path, missing_direct_path],
        targets_file=targets_file,
    )

    assert merged == [
        direct_path,
        missing_direct_path,
        scoped_path,
    ]


def test_merge_scoped_target_paths_treats_missing_targets_file_as_empty(
    tmp_path: Path,
) -> None:
    targets_file = tmp_path / module.SCOPED_TARGETS_DIR / 'ruff.txt'
    direct_path = Path('packages/direct.py')

    merged = module.merge_scoped_target_paths(
        [direct_path],
        targets_file=targets_file,
    )

    assert merged == [direct_path]


def test_merge_scoped_target_strings_skips_missing_scoped_file_entries(
    tmp_path: Path,
) -> None:
    targets_file = tmp_path / module.SCOPED_TARGETS_DIR / 'mypy.txt'
    scoped_path = Path('packages/scoped.py')
    (tmp_path / scoped_path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / scoped_path).write_text('VALUE = 1\n', encoding='utf-8')
    targets_file.parent.mkdir(parents=True, exist_ok=True)
    targets_file.write_text(
        'packages/scoped.py\npackages/missing_scoped.py\n',
        encoding='utf-8',
    )
    merged = module.merge_scoped_target_strings(
        ['packages/direct.py'],
        targets_file=targets_file,
    )

    assert merged == [
        'packages/direct.py',
        'packages/scoped.py',
    ]


def test_merge_scoped_target_strings_treats_missing_targets_file_as_empty(
    tmp_path: Path,
) -> None:
    targets_file = tmp_path / module.SCOPED_TARGETS_DIR / 'mypy.txt'

    merged = module.merge_scoped_target_strings(
        ['packages/direct.py'],
        targets_file=targets_file,
    )

    assert merged == ['packages/direct.py']


def test_merge_scoped_target_strings_uses_explicit_root_when_targets_file_is_noncanonical(
    tmp_path: Path,
) -> None:
    targets_root = tmp_path / 'workspace'
    targets_file = tmp_path / 'artifacts' / 'targets.txt'
    scoped_path = Path('packages/scoped.py')
    (targets_root / scoped_path).parent.mkdir(parents=True, exist_ok=True)
    (targets_root / scoped_path).write_text('VALUE = 1\n', encoding='utf-8')
    targets_file.parent.mkdir(parents=True, exist_ok=True)
    targets_file.write_text(
        'packages/scoped.py\npackages/missing_scoped.py\n',
        encoding='utf-8',
    )

    merged = module.merge_scoped_target_strings(
        ['packages/direct.py'],
        targets_file=targets_file,
        root=targets_root,
    )

    assert merged == [
        'packages/direct.py',
        'packages/scoped.py',
    ]
