"""DocOS control-plane shared helpers.

Responsibility: Provide common path and timestamp normalization for DocOS scripts.
Usage: Import in DocOS check/sync/rollout scripts.
Boundary: Pure helpers only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence
from typing import cast

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.paths.resolution import resolve_repo_path as resolve_repo_path_source

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'iter_registry_documents',
    'load_redirect_entries',
    'load_toml_payload',
    'resolve_repo_path',
    'resolve_redirect_target',
    'utc_now_timestamp',
    'utc_today',
    'utc_today_iso',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_REDIRECT_HOPS = 8

# ============================================================================
# Public API
# ============================================================================


def resolve_repo_path(root: Path, value: str) -> Path:
    """Resolve a potentially relative path from repository root.

    Args:
        root (Path): Repository root path.
        value (str): Path string (absolute or relative).

    Returns:
        Path: Absolute resolved path.
    """
    return resolve_repo_path_source(root, value)


def load_toml_payload(path: Path) -> dict:
    """Load TOML payload from *path* when present."""
    if not path.exists():
        return {}
    return cast(dict, tomllib.loads(read_text(path, encoding='utf-8')))


def iter_registry_documents(payload: dict) -> List[dict]:
    """Return registry document records from current or legacy payload keys."""
    raw = payload.get('documents')
    if not isinstance(raw, list):
        fallback = payload.get('docs')
        raw = fallback if isinstance(fallback, list) else []
    return [dict(item) for item in raw if isinstance(item, dict)]


def load_redirect_entries(path: Path) -> List[Dict[str, str]]:
    """Return normalized redirect entries from redirects TOML."""
    payload = load_toml_payload(path)
    redirects: List[Dict[str, str]] = []
    for item in payload.get('redirects', []):
        if not isinstance(item, dict):
            continue
        source = _normalize_rel_path(item.get('from', ''))
        target = _normalize_rel_path(item.get('to', ''))
        match = str(item.get('match', 'exact')).strip().lower()
        if not source or not target or match not in {'exact', 'prefix'}:
            continue
        redirects.append({'from': source, 'to': target, 'match': match})
    redirects.sort(key=lambda item: (0 if item['match'] == 'exact' else 1, -len(item['from'])))
    return redirects


def resolve_redirect_target(target: str, redirects: Sequence[Dict[str, str]]) -> str:
    """Resolve *target* through redirect rules, preserving anchors when needed."""
    current = str(target).strip().replace('\\', '/')
    seen = set()
    hops = 0
    while current and current not in seen and hops < _MAX_REDIRECT_HOPS:
        seen.add(current)
        file_part, anchor = _split_link_target(current)
        updated = None
        for item in redirects:
            source = item['from']
            destination = item['to']
            if item['match'] == 'exact':
                if file_part != source:
                    continue
                updated = destination
            else:
                if not source or not file_part.startswith(source):
                    continue
                if destination.endswith('/'):
                    suffix = file_part[len(source) :].lstrip('/')
                    updated = destination + suffix
                else:
                    updated = destination
            break
        if updated is None:
            break
        updated_file, updated_anchor = _split_link_target(updated)
        current_anchor = updated_anchor or anchor
        current = updated_file + ('#{0}'.format(current_anchor) if current_anchor else '')
        hops += 1
    return current


def utc_today() -> date:
    """Return current UTC calendar date.

    Returns:
        date: Current UTC date.
    """
    return datetime.now(timezone.utc).date()


def utc_today_iso() -> str:
    """Return current UTC date in ISO-8601 format.

    Returns:
        str: Date string in ``YYYY-MM-DD`` format.
    """
    return utc_today().isoformat()


def utc_now_timestamp() -> str:
    """Return current UTC timestamp in report-friendly format.

    Returns:
        str: Timestamp string in ``YYYY-MM-DDTHH:MM:SSZ`` format.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_rel_path(value: object) -> str:
    """Normalize a relative control-plane path token."""
    return str(value or '').strip().replace('\\', '/')


def _split_link_target(target: str) -> Sequence[str]:
    """Split a markdown target into file and anchor components."""
    if '#' not in target:
        return target, ''
    file_part, anchor = target.split('#', 1)
    return file_part, anchor
