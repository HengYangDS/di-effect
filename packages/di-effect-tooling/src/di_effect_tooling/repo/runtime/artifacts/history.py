"""Artifact-history helpers for repo-local runtime surfaces.

Responsibility: load JSON artifact payloads and apply shared generated_at window filtering.
Usage: import ``generated_at`` or ``iter_recent_artifact_payloads`` from package/runtime tooling.
Boundary: repo-local JSON artifact loading only; no chronicle, scoring, or subprocess logic.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Iterator
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.stdlib.datetime import datetime_fromisoformat
from di_effect_stdlib.runtime.time import utc_datetime
from di_effect_tooling.repo.runtime.artifacts.loading import load_artifact_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def generated_at(payload: object) -> Optional[datetime]:
    """Return the parsed generated_at timestamp for one artifact payload."""
    mapping = mapping_or_empty(payload)
    return _parse_utc_timestamp(str(mapping.get('generated_at') or ''))


def window_cutoff(*, window_days: int) -> datetime:
    """Return the shared UTC cutoff for one rolling history window."""
    return utc_datetime() - timedelta(days=window_days)


def iter_recent_artifact_payloads(
    *,
    root: Path,
    history_glob: str,
    window_days: int,
    latest_path: Optional[Path] = None,
) -> Iterator[Tuple[Path, Dict[str, object]]]:
    """Yield recent artifact payloads from one latest path plus history glob."""
    cutoff = window_cutoff(window_days=window_days)
    for path in _iter_history_paths(root=root, history_glob=history_glob, latest_path=latest_path):
        payload = load_artifact_mapping(path)
        reported_at = generated_at(payload)
        if reported_at is not None and reported_at < cutoff:
            continue
        yield path, payload


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_history_paths(
    *,
    root: Path,
    history_glob: str,
    latest_path: Optional[Path],
) -> Iterator[Path]:
    seen: Set[str] = set()
    if latest_path is not None and latest_path.exists():
        latest_key = str(latest_path)
        seen.add(latest_key)
        yield latest_path
    for path in sorted(root.glob(history_glob)):
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        yield path


def _parse_utc_timestamp(raw: str) -> Optional[datetime]:
    value = raw.strip()
    if not value:
        return None
    try:
        if value.endswith('Z'):
            return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        parsed = datetime_fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)
