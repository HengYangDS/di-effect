"""ACP-2 event storage."""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Dict
from typing import List

from scripts.agents.core.lock import _FileLock
from scripts.agents.core.paths import _ensure_layout
from scripts.agents.core.paths import _paths
from scripts.agents.core.time import _now_ts

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_append_event',
    '_load_events',
]

# ============================================================================
# Helpers
# ============================================================================


def _append_event(event: Dict) -> None:
    _ensure_layout()
    event.setdefault('ts', _now_ts())
    paths = _paths()
    with _FileLock(paths.lock_file), paths.events_file.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(event, ensure_ascii=True, separators=(',', ':')) + '\n')


def _load_events() -> List[Dict]:
    paths = _paths()
    if not paths.events_file.exists():
        return []
    events: List[Dict] = []
    for raw in paths.events_file.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events
