"""Tests for scripts.maintenance.normalize_tools_state."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import normalize_tools_state as module

# ============================================================================
# Tests
# ============================================================================


def test_normalize_legacy_tool_backups_plans_move(tmp_path: Path) -> None:
    legacy_file = tmp_path / 'var' / 'backups' / 'tools-state' / 'snapshot-1' / 'state.txt'
    legacy_file.parent.mkdir(parents=True, exist_ok=True)
    legacy_file.write_text('state', encoding='utf-8')
    actions = []

    module._normalize_legacy_tool_backups(tmp_path, actions, apply=False)  # noqa: SLF001

    assert any(
        'var' in action and 'backups' in action and 'tools-state' in action for action in actions
    )
    assert not any(action.startswith('RMDIR ') for action in actions)


def test_normalize_legacy_tool_backups_moves_and_prunes_root(tmp_path: Path) -> None:
    legacy_file = tmp_path / 'var' / 'backups' / 'tools-state' / 'snapshot-1' / 'state.txt'
    legacy_file.parent.mkdir(parents=True, exist_ok=True)
    legacy_file.write_text('state', encoding='utf-8')
    actions = []

    module._normalize_legacy_tool_backups(tmp_path, actions, apply=True)  # noqa: SLF001

    migrated = tmp_path / 'var' / 'tools' / 'backups' / 'tools-state' / 'snapshot-1' / 'state.txt'
    assert migrated.read_text(encoding='utf-8') == 'state'
    assert not (tmp_path / 'var' / 'backups').exists()
