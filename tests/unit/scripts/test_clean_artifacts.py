"""Tests for scripts.maintenance.clean_artifacts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import clean_artifacts

# ============================================================================
# Tests
# ============================================================================


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


def test_split_preserve_first_targets_keeps_hidden_ide_state(tmp_path: Path):
    shelf_dir = tmp_path / '.idea' / 'shelf'
    shelf_dir.mkdir(parents=True)
    cache_dir = tmp_path / '.pytest_cache'
    cache_dir.mkdir()

    cleanable, preserve_first = clean_artifacts._split_preserve_first_targets(  # noqa: SLF001
        tmp_path,
        [shelf_dir, cache_dir],
    )

    assert cleanable == [cache_dir]
    assert preserve_first == [shelf_dir]


def test_run_dry_run_blocks_preserve_first_hidden_ide_state(monkeypatch, tmp_path: Path):
    messages = []
    shelf_dir = tmp_path / '.idea' / 'shelf'
    shelf_dir.mkdir(parents=True)

    monkeypatch.setattr(clean_artifacts, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(clean_artifacts, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        clean_artifacts,
        'iter_paths_by_root_glob',
        lambda root, patterns: [shelf_dir],
    )
    monkeypatch.setattr(clean_artifacts, 'emit_line', messages.append)

    exit_code = clean_artifacts.run(
        ctx=None,
        apply=False,
        include_var=False,
        include_tools=False,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert messages == [
        'Manual recovery required before cleanup:',
        '- .idea/shelf',
        'Run `python -m scripts.git.recover_ide_shelf` from the affected checkout; add '
        '`--drop-source` after the recovery archive succeeds.',
    ]


def test_run_apply_cleans_cleanable_targets_but_keeps_preserve_first(monkeypatch, tmp_path: Path):
    messages = []
    shelf_dir = tmp_path / '.idea' / 'shelf'
    shelf_dir.mkdir(parents=True)
    cache_dir = tmp_path / '.pytest_cache'
    cache_dir.mkdir()

    monkeypatch.setattr(clean_artifacts, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(clean_artifacts, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        clean_artifacts,
        'iter_paths_by_root_glob',
        lambda root, patterns: [shelf_dir, cache_dir],
    )
    monkeypatch.setattr(clean_artifacts, 'emit_line', messages.append)

    exit_code = clean_artifacts.run(
        ctx=None,
        apply=True,
        include_var=False,
        include_tools=False,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert shelf_dir.exists()
    assert not cache_dir.exists()
    assert messages == [
        'Manual recovery required before cleanup:',
        '- .idea/shelf',
        'Run `python -m scripts.git.recover_ide_shelf` from the affected checkout; add '
        '`--drop-source` after the recovery archive succeeds.',
        'Removed .pytest_cache',
    ]
