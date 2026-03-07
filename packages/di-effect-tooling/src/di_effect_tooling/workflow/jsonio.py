"""JSON and timestamp helpers for workflow scripts.

Responsibility: Provide safe JSON/JSONL readers and UTC timestamp formatting helpers.
Usage: Reuse in maintenance/check scripts to avoid duplicated IO helpers.
Boundary: Pure file parsing and timestamp formatting only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_json_object',
    'load_jsonl_objects',
    'utc_now_timestamp',
]

# ============================================================================
# Public API
# ============================================================================


def load_json_object(path: Path) -> Dict[str, object]:
    """Load a JSON object from path with safe fallback.

    Args:
        path (Path): Input JSON file path.

    Returns:
        Dict[str, object]: Parsed object payload, or an empty dict.
    """
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    return payload if isinstance(payload, dict) else {}


def load_jsonl_objects(path: Path) -> List[Dict[str, object]]:
    """Load JSONL object rows from path.

    Args:
        path (Path): Input JSONL file path.

    Returns:
        List[Dict[str, object]]: Parsed object rows.
    """
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def utc_now_timestamp() -> str:
    """Return the current UTC timestamp in canonical format.

    Returns:
        str: UTC timestamp in ``YYYY-MM-DDTHH:MM:SSZ`` format.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
