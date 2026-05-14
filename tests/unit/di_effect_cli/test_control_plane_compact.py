"""Tests for the control-plane compact command."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.control_plane.commands.operations.compact as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_compact_compacts_chronicle_and_syncs_views(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []
    result = {
        'status': 'compacted',
        'row_count': 3,
        'changed_row_count': 1,
        'bytes_saved': 12,
        'archive_path': (tmp_path / 'archive' / 'chronicle.jsonl').as_posix(),
    }
    paths = TestNamespace(
        root=tmp_path,
        chronicle_file=tmp_path / 'var' / 'system' / 'chronicle.jsonl',
        base_dir=tmp_path / 'var' / 'tools' / 'control_plane',
    )
    monkeypatch.setattr(module, 'get_paths', lambda: paths)
    monkeypatch.setattr(module, 'checkout_single_writer_error', lambda _root: '')
    monkeypatch.setattr(
        module,
        'compact_chronicle_file',
        lambda *args, **kwargs: calls.append(('compact', args, kwargs)) or result,
    )
    monkeypatch.setattr(
        module,
        'sync_active_directive',
        lambda **kwargs: calls.append(('sync-directive', kwargs)),
    )
    monkeypatch.setattr(
        module,
        'resolve_control_plane_snapshot',
        lambda **kwargs: calls.append(('snapshot', kwargs)) or object(),
    )
    monkeypatch.setattr(
        module,
        'sync_control_plane_views',
        lambda **kwargs: calls.append(('sync-views', kwargs)),
    )

    code = module.run_compact(TestNamespace(dry_run=False, json=True, json_lines=False))

    assert code == 0
    assert calls[0][0] == 'compact'
    assert calls[0][2]['archive_dir'] == paths.base_dir / 'archive'
    assert ('sync-directive', {'paths': paths, 'enforce_single_writer': False}) in calls
    assert any(call[0] == 'sync-views' for call in calls)


def test_run_compact_dry_run_skips_single_writer_and_view_sync(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []
    paths = TestNamespace(
        root=tmp_path,
        chronicle_file=tmp_path / 'var' / 'system' / 'chronicle.jsonl',
        base_dir=tmp_path / 'var' / 'tools' / 'control_plane',
    )
    monkeypatch.setattr(module, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        module,
        'checkout_single_writer_error',
        lambda _root: calls.append(('single-writer',)) or '',
    )
    monkeypatch.setattr(
        module,
        'compact_chronicle_file',
        lambda *args, **kwargs: (
            calls.append(('compact', args, kwargs))
            or {
                'status': 'dry-run',
                'row_count': 3,
                'changed_row_count': 1,
                'bytes_saved': 12,
                'archive_path': '',
            }
        ),
    )
    monkeypatch.setattr(module, 'sync_active_directive', lambda **kwargs: calls.append(('sync',)))
    monkeypatch.setattr(
        module, 'sync_control_plane_views', lambda **kwargs: calls.append(('sync',))
    )

    code = module.run_compact(TestNamespace(dry_run=True, json=True, json_lines=False))

    assert code == 0
    assert not any(call[0] == 'single-writer' for call in calls)
    assert not any(call[0] == 'sync' for call in calls)
    assert calls[0][2]['dry_run'] is True


def test_run_compact_plain_summary_tolerates_unexpected_payload(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    paths = TestNamespace(
        root=tmp_path,
        chronicle_file=tmp_path / 'var' / 'system' / 'chronicle.jsonl',
        base_dir=tmp_path / 'var' / 'tools' / 'control_plane',
    )
    monkeypatch.setattr(module, 'get_paths', lambda: paths)
    monkeypatch.setattr(module, 'compact_chronicle_file', lambda *args, **kwargs: object())

    code = module.run_compact(TestNamespace(dry_run=True, json=False, json_lines=False))

    assert code == 0
    assert (
        'Control-plane compact: status=unknown, rows=0, changed=0, bytes-saved=0'
        in capsys.readouterr().out
    )
