"""Tests for scaffold writing primitives."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.scaffold.writing as module
from tests.unit.di_effect_tooling.support.reporting import capture_message_sink

# ============================================================================
# Tests
# ============================================================================


def test_write_scaffold_targets_writes_newline_normalized_files(tmp_path: Path) -> None:
    messages, emit = capture_message_sink()
    target = tmp_path / 'var' / 'example.txt'

    exit_code = module.write_scaffold_targets(
        [module.ScaffoldTarget(target, 'body')],
        root=tmp_path,
        overwrite=False,
        emit=emit,
    )

    assert exit_code == 0
    assert target.read_text(encoding='utf-8') == 'body\n'
    assert messages == ['Wrote: var/example.txt']


def test_write_scaffold_targets_refuses_existing_files_without_overwrite(
    tmp_path: Path,
) -> None:
    messages, emit = capture_message_sink()
    target = tmp_path / 'var' / 'example.txt'
    target.parent.mkdir(parents=True)
    target.write_text('original\n', encoding='utf-8')

    exit_code = module.write_scaffold_targets(
        [module.ScaffoldTarget(target, 'replacement')],
        root=tmp_path,
        overwrite=False,
        emit=emit,
    )

    assert exit_code == 1
    assert target.read_text(encoding='utf-8') == 'original\n'
    assert messages == [
        'Scaffold already exists. Use --overwrite to replace:',
        '  var/example.txt',
    ]


def test_write_scaffold_targets_overwrites_existing_files_when_requested(
    tmp_path: Path,
) -> None:
    messages, emit = capture_message_sink()
    target = tmp_path / 'var' / 'example.txt'
    target.parent.mkdir(parents=True)
    target.write_text('original\n', encoding='utf-8')

    exit_code = module.write_scaffold_targets(
        [module.ScaffoldTarget(target, 'replacement\n')],
        root=tmp_path,
        overwrite=True,
        emit=emit,
    )

    assert exit_code == 0
    assert target.read_text(encoding='utf-8') == 'replacement\n'
    assert messages == ['Wrote: var/example.txt']
