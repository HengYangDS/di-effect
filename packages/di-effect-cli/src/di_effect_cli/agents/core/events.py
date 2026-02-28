"""ACP-2 event storage.

Responsibility: Append and load ACP-2 events from the shared log.
Usage: Call append_event() to persist events and load_events() to read history.
Boundary: Does not interpret event semantics beyond serialization.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Dict
from typing import List

from di_effect_cli.agents.core.json_io import json_line
from di_effect_cli.agents.core.lock import FileLock
from di_effect_cli.agents.core.paths import ensure_layout
from di_effect_cli.agents.core.paths import get_paths
from di_effect_cli.agents.core.time import now_ts

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'append_event',
    'load_events',
]

# ============================================================================
# Public API
# ============================================================================


def append_event(event: Dict) -> None:
    """Append an event to the ACP-2 event log.

    Args:
        event (Dict): Event payload to append.
    """
    ensure_layout()
    event.setdefault('ts', now_ts())
    paths = get_paths()
    with FileLock(paths.lock_file), paths.events_file.open(
        'a', encoding='utf-8', newline='\n'
    ) as handle:
        handle.write(json_line(event))


def load_events() -> List[Dict]:
    """Load all events from the ACP-2 event log.

    Returns:
        List[Dict]: Parsed event records.
    """
    paths = get_paths()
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
