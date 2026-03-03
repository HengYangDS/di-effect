"""Auto-heal MCP memory DB pollution from repo root into var/tools/mcp/memory."""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_ROOT_MEMORY_FILENAMES = (
    'memory.db',
    'memory.db-wal',
    'memory.db-shm',
    'memory.db-journal',
)

# ============================================================================
# Helpers
# ============================================================================


def _is_root_memory_pollution_name(name: str) -> bool:
    """Return True when filename looks like root-level MCP memory pollution."""
    if name in _ROOT_MEMORY_FILENAMES:
        return True
    return 'MEMORY_DB_PATH' in name


def _find_root_pollution(root: Path) -> List[Path]:
    """Return root-level files that match known memory DB pollution names."""
    offenders: List[Path] = []
    for entry in root.iterdir():
        if not entry.is_file():
            continue
        if _is_root_memory_pollution_name(entry.name):
            offenders.append(entry)
    return sorted(offenders)


def _target_name_for_source_name(name: str) -> Optional[str]:
    """Map pollution filenames to canonical memory DB filenames."""
    lower_name = name.lower()
    if lower_name.endswith('-wal'):
        return 'memory.db-wal'
    if lower_name.endswith('-shm'):
        return 'memory.db-shm'
    if lower_name.endswith('-journal'):
        return 'memory.db-journal'
    if lower_name.endswith('.db') or 'memory_db_path' in lower_name:
        return 'memory.db'
    return None


def _resolve_target_path(memory_dir: Path, source_name: str, target_name: str) -> Path:
    """Resolve destination path, avoiding overwrite by using a recovered subdir."""
    target_path = memory_dir / target_name
    if not target_path.exists():
        return target_path
    recovered_dir = memory_dir / 'recovered'
    recovered_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    return recovered_dir / f'{timestamp}-{source_name}'


def _append_heal_event(
    root: Path,
    moved: List[Dict[str, str]],
    skipped: List[Dict[str, str]],
    failures: List[Dict[str, str]],
) -> None:
    """Append heal summary into var/tools/mcp/events.jsonl."""
    event_path = (root / 'var' / 'tools' / 'mcp' / 'events.jsonl').resolve()
    event_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'event': 'mcp_memory_root_heal',
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'moved': moved,
        'skipped': skipped,
        'failures': failures,
    }
    with event_path.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(payload, ensure_ascii=True))
        handle.write('\n')


def _is_lock_failure_reason(reason: str) -> bool:
    """Return True when failure reason indicates file lock contention."""
    text = reason.lower()
    lock_markers = (
        'winerror 32',
        'another process is using this file',
        'used by another process',
        'being used by another process',
        'resource busy',
        'file is locked',
        '另一个程序正在使用此文件',
    )
    return any(marker in text for marker in lock_markers)


def _heal_pollution(root: Path, offenders: List[Path]) -> int:
    """Move offending root files into canonical memory directory and log event."""
    memory_dir = (root / 'var' / 'tools' / 'mcp' / 'memory').resolve()
    memory_dir.mkdir(parents=True, exist_ok=True)
    moved: List[Dict[str, str]] = []
    skipped: List[Dict[str, str]] = []
    failures: List[Dict[str, str]] = []
    for source_path in offenders:
        target_name = _target_name_for_source_name(source_path.name)
        if not target_name:
            skipped.append(
                {
                    'source': str(source_path),
                    'reason': 'unsupported filename',
                }
            )
            continue
        target_path = _resolve_target_path(memory_dir, source_path.name, target_name)
        try:
            shutil.move(str(source_path), str(target_path))
        except OSError as exc:
            failures.append(
                {
                    'source': str(source_path),
                    'target': str(target_path),
                    'reason': str(exc),
                }
            )
            continue
        moved.append({'source': str(source_path), 'target': str(target_path)})
    _append_heal_event(root, moved, skipped, failures)
    blocking_failures = [item for item in failures if not _is_lock_failure_reason(item['reason'])]
    locked_failures = [item for item in failures if _is_lock_failure_reason(item['reason'])]
    if blocking_failures:
        emit_line('MCP memory root heal failed for some files:')
        for item in blocking_failures:
            emit_line(f'- {item["source"]} -> {item["target"]} ({item["reason"]})')
        return 1
    if locked_failures:
        emit_line('MCP memory root heal deferred locked files:')
        for item in locked_failures:
            emit_line(f'- {item["source"]} -> {item["target"]} ({item["reason"]})')
    if moved:
        emit_line('MCP memory root heal moved files:')
        for item in moved:
            emit_line(f'- {item["source"]} -> {item["target"]}')
    if skipped:
        emit_line('MCP memory root heal skipped files:')
        for item in skipped:
            emit_line(f'- {item["source"]} ({item["reason"]})')
    if not moved and not skipped:
        emit_line('MCP memory root heal found no actionable files.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    offenders = _find_root_pollution(root)
    if not offenders:
        emit_line('No MCP memory root pollution detected.')
        return 0
    return _heal_pollution(root, offenders)


if __name__ == '__main__':
    raise SystemExit(main())
