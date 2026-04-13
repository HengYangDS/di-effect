"""Agent structured telemetry logic.

Responsibility: implement telemetry event emission and stream management (JSONL).
Usage: import from common agent runtime or autopilot sessions.
Boundary: local filesystem writes only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import time
from pathlib import Path
from typing import Optional

from di_effect_stdlib.io.text import open_text
from di_effect_core.events.agent import TelemetryEvent
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TELEMETRY_DIR_REL',
    'emit_telemetry_event',
]

# ============================================================================
# Types and Constants
# ============================================================================

TELEMETRY_DIR_REL = Path('var/tools/agents/telemetry')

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
    """Emit one structured telemetry event to the agent's stream.

    Args:
        agent_id (str): Unique identity of the agent.
        level (str): Event level (INFO, WARN, ERROR).
        category (str): Event category.
        message (str): Event message.
        metadata (Optional[dict]): Structured payload.
        root (Optional[Path]): Repository root.

    Returns:
        Path: The telemetry stream file path.
    """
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

    stream_path = telemetry_dir / f"{agent_id}.jsonl"
    
    # Simple dict mapping for serialization
    payload = {
        'agent_id': event.agent_id,
        'timestamp': event.timestamp,
        'level': event.level,
        'category': event.category,
        'message': event.message,
        'metadata': event.metadata,
    }
    
    line = json.dumps(payload, sort_keys=True) + "\n"
    with open_text(stream_path, mode='a', encoding='utf-8') as f:
        f.write(line)
    
    return stream_path
