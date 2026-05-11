"""Agent structured telemetry logic.

Responsibility: implement telemetry event emission and stream management (JSONL).
Usage: import from common agent runtime or autopilot sessions.
Boundary: local filesystem writes only.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from pathlib import Path
from typing import Optional

from di_effect_core.events.agent import TelemetryEvent
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.io.text import open_text
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

TELEMETRY_DIR_REL = Path('var/tools/control_plane/telemetry')

# ============================================================================
# Public API
# ============================================================================


def emit_telemetry_event(
    agent_id: str,
    level: str,
    category: str,
    message: str,
    *,
    metadata: Optional[dict] = None,
    root: Optional[Path] = None,
) -> Path:
    """Emit one structured telemetry event to the agent's stream."""
    effective_root = root or repo_root()
    telemetry_dir = effective_root / TELEMETRY_DIR_REL
    telemetry_dir.mkdir(parents=True, exist_ok=True)

    event = TelemetryEvent(
        agent_id=agent_id,
        timestamp=int(time.time()),
        level=level.upper(),
        category=category,
        message=message,
        metadata=metadata or {},
    )

    stream_path = telemetry_dir / f'{agent_id}.jsonl'

    # Simple dict mapping for serialization
    payload = {
        'agent_id': event.agent_id,
        'timestamp': event.timestamp,
        'level': event.level,
        'category': event.category,
        'message': event.message,
        'metadata': event.metadata,
    }

    line = dump_json_document(payload, indent=None, sort_keys=True) + '\n'
    with open_text(stream_path, mode='a', encoding='utf-8') as f:
        f.write(line)

    return stream_path
