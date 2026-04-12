"""Heartbeat freshness helpers for repo-local runtime processes.

Responsibility: Provide one canonical heartbeat age/freshness kernel for local runtime adapters.
Usage: Reuse for scheduler, service, and Temporal worker heartbeat checks.
Boundary: Pure filesystem reads and timestamp parsing; no process or network side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_tooling.workflow.coercion import parse_utc_timestamp

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_HEARTBEAT_TIMESTAMP_KEYS',
    'TEMPORAL_WORKER_HEARTBEAT_STATES',
    'TEMPORAL_WORKER_HEARTBEAT_TIMESTAMP_KEYS',
    'heartbeat_age_seconds',
    'temporal_worker_heartbeat_is_fresh',
]

# ============================================================================
# Constants
# ============================================================================

DEFAULT_HEARTBEAT_TIMESTAMP_KEYS: Tuple[str, ...] = (
    'updated_at',
    'heartbeat_at',
    'timestamp',
)
TEMPORAL_WORKER_HEARTBEAT_TIMESTAMP_KEYS: Tuple[str, ...] = (
    'generated_at',
    *DEFAULT_HEARTBEAT_TIMESTAMP_KEYS,
)
TEMPORAL_WORKER_HEARTBEAT_STATES: Tuple[str, ...] = (
    'running',
    'starting',
)

# ============================================================================
# Public API
# ============================================================================


def heartbeat_age_seconds(
    path: Union[str, Path],
    *,
    timestamp_keys: Sequence[str] = DEFAULT_HEARTBEAT_TIMESTAMP_KEYS,
    now: Optional[datetime] = None,
) -> Optional[float]:
    """Return heartbeat age seconds from payload timestamps or file mtime."""
    candidate = Path(path)
    if not candidate.exists():
        return None
    payload = _load_heartbeat_mapping(candidate)
    return _heartbeat_age_seconds_from_payload(
        candidate,
        payload=payload,
        timestamp_keys=timestamp_keys,
        now=now,
    )


def temporal_worker_heartbeat_is_fresh(
    path: Union[str, Path],
    *,
    max_age_seconds: Union[int, float],
    now: Optional[datetime] = None,
) -> bool:
    """Return whether one Temporal worker heartbeat is fresh and runnable."""
    candidate = Path(path)
    if not candidate.exists():
        return False
    payload = _load_heartbeat_mapping(candidate)
    state = str(payload.get('state') or '').strip().lower()
    if state not in TEMPORAL_WORKER_HEARTBEAT_STATES:
        return False
    age_seconds = _heartbeat_age_seconds_from_payload(
        candidate,
        payload=payload,
        timestamp_keys=TEMPORAL_WORKER_HEARTBEAT_TIMESTAMP_KEYS,
        now=now,
    )
    if age_seconds is None:
        return False
    return float(age_seconds) <= max(10.0, float(max_age_seconds))


# ============================================================================
# Helpers
# ============================================================================


def _heartbeat_age_seconds_from_payload(
    path: Path,
    *,
    payload: Dict[str, object],
    timestamp_keys: Sequence[str],
    now: Optional[datetime],
) -> Optional[float]:
    """Compute heartbeat age from one parsed payload and file path."""
    active_now = _normalize_now(now)
    for key in timestamp_keys:
        raw_value = payload.get(key)
        if not isinstance(raw_value, str) or not raw_value.strip():
            continue
        parsed = parse_utc_timestamp(raw_value)
        if parsed is None:
            continue
        return max(0.0, (active_now - parsed).total_seconds())
    try:
        modified_at = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    except OSError:
        return None
    return max(0.0, (active_now - modified_at).total_seconds())


def _load_heartbeat_mapping(path: Path) -> Dict[str, object]:
    """Load one heartbeat payload defensively as a mapping."""
    try:
        payload = load_optional_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {}
    return {str(key): value for key, value in payload.items()}


def _normalize_now(now: Optional[datetime]) -> datetime:
    """Normalize one optional datetime to UTC."""
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)
