"""Tests for control-plane presence lifecycle cleanup."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path

import pytest

import di_effect_cli.control_plane.state.runtime.presence as module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_load_agent_heartbeats_archives_retired_file_presence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    now = datetime(2099, 1, 10, tzinfo=timezone.utc)
    base_dir = tmp_path / 'var' / 'tools' / 'control_plane'
    presence_dir = base_dir / 'presence'
    old_path = presence_dir / 'agent-1.json'
    write_json_mapping(
        old_path,
        {
            'agent_id': 'agent-1',
            'ts': (now - timedelta(days=8)).isoformat(),
        },
        ensure_parent=True,
    )
    monkeypatch.setattr(module, 'utc_datetime', lambda: now)
    monkeypatch.setattr(module, 'prune_stale_pulses', lambda **kwargs: None)
    monkeypatch.setattr(module, 'list_active_pulses', lambda **kwargs: [])

    heartbeats = module.load_agent_heartbeats(
        paths=TestNamespace(
            root=tmp_path,
            checkout_root=tmp_path,
            base_dir=base_dir,
        )
    )

    assert heartbeats == []
    assert not old_path.exists()
    assert (presence_dir / 'archive' / 'agent-1.json').is_file()


def test_load_agent_heartbeats_keeps_fresh_file_presence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    now = datetime(2099, 1, 10, tzinfo=timezone.utc)
    base_dir = tmp_path / 'var' / 'tools' / 'control_plane'
    presence_dir = base_dir / 'presence'
    write_json_mapping(
        presence_dir / 'agent-1.json',
        {
            'agent_id': 'agent-1',
            'ts': (now - timedelta(minutes=2)).isoformat(),
        },
        ensure_parent=True,
    )
    monkeypatch.setattr(module, 'utc_datetime', lambda: now)
    monkeypatch.setattr(module, 'prune_stale_pulses', lambda **kwargs: None)
    monkeypatch.setattr(module, 'list_active_pulses', lambda **kwargs: [])

    heartbeats = module.load_agent_heartbeats(
        paths=TestNamespace(
            root=tmp_path,
            checkout_root=tmp_path,
            base_dir=base_dir,
        )
    )

    assert [heartbeat['agent_id'] for heartbeat in heartbeats] == ['agent-1']
    assert not (presence_dir / 'archive' / 'agent-1.json').exists()
