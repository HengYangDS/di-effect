"""Tests for scripts.maintenance.heal_mcp_memory_root_pollution."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from scripts.maintenance import heal_mcp_memory_root_pollution as heal

# ============================================================================
# Tests
# ============================================================================


def test_target_name_mapping_handles_placeholder_variants():
    assert heal._target_name_for_source_name('${MEMORY_DB_PATH}') == 'memory.db'  # noqa: SLF001
    assert heal._target_name_for_source_name('${MEMORY_DB_PATH}-wal') == 'memory.db-wal'  # noqa: SLF001
    assert heal._target_name_for_source_name('${MEMORY_DB_PATH}-shm') == 'memory.db-shm'  # noqa: SLF001


def test_find_root_pollution_only_scans_repo_root(tmp_path: Path):
    (tmp_path / '${MEMORY_DB_PATH}').write_text('', encoding='utf-8')
    nested = tmp_path / 'var' / 'tools'
    nested.mkdir(parents=True)
    (nested / '${MEMORY_DB_PATH}-wal').write_text('', encoding='utf-8')
    offenders = heal._find_root_pollution(tmp_path)  # noqa: SLF001
    assert [item.name for item in offenders] == ['${MEMORY_DB_PATH}']


def test_heal_pollution_moves_files_and_writes_event(tmp_path: Path):
    source = tmp_path / '${MEMORY_DB_PATH}-wal'
    source.write_text('wal', encoding='utf-8')
    exit_code = heal._heal_pollution(tmp_path, [source])  # noqa: SLF001
    assert exit_code == 0
    target = tmp_path / 'var' / 'tools' / 'mcp' / 'memory' / 'memory.db-wal'
    assert target.exists()
    event_path = tmp_path / 'var' / 'tools' / 'mcp' / 'events.jsonl'
    lines = event_path.read_text(encoding='utf-8').strip().splitlines()
    assert lines
    payload = json.loads(lines[-1])
    assert payload['event'] == 'mcp_memory_root_heal'
    assert payload['moved']
