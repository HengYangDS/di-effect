"""Shared helpers for repo-local JSON artifact reads and history snapshots.

Responsibility: Keep JSON artifact loading and timestamped history snapshot
writing consistent across opportunity, governance, autonomy, and dashboard
surfaces.
Usage: Import these helpers instead of hand-writing JSON fallback and history
snapshot logic in individual scripts or repo runtimes.
Boundary: Filesystem JSON read/write only; no scoring, planning, or provider IO.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_artifact_mapping',
    'load_artifact_rows',
    'write_history_snapshot',
]


def load_artifact_mapping(
    path: Path,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> Dict[str, object]:
    """Load one JSON artifact mapping with empty-dict fallback."""
    try:
        return load_optional_json_mapping(path, encoding=encoding, errors=errors)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {}


def load_artifact_rows(
    path: Path,
    *,
    key: str = 'opportunities',
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> List[Dict[str, object]]:
    """Load typed mapping rows from one JSON artifact payload."""
    payload = load_artifact_mapping(path, encoding=encoding, errors=errors)
    rows = payload.get(key)
    if not isinstance(rows, list):
        return []
    return [cast(Dict[str, object], item) for item in rows if isinstance(item, dict)]


def write_history_snapshot(
    report_path: Path,
    payload: Dict[str, object],
    *,
    stem: str,
    newline: str = '\n',
) -> Path:
    """Write one timestamped JSON history snapshot beside the latest report."""
    history_dir = report_path.parent / 'history'
    history_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    history_path = history_dir / '{0}_{1}.json'.format(str(stem).strip() or 'snapshot', stamp)
    write_json_document(
        history_path,
        payload,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        encoding='utf-8',
        newline=newline,
    )
    return history_path
