"""DocOS control-plane helpers.

Responsibility: normalize registry payloads, redirects, paths, and clock values used by DocOS
registry, artifact, and governance surfaces.
Usage: import from DocOS registry, artifact, and governance modules.
Boundary: pure data/path helpers only; command execution lives in rollout and CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence

import di_effect_tooling.repo.paths.resolution
import di_effect_tooling.repo.paths.strings
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_REDIRECT_HOPS = 8

# ============================================================================
# Public API
# ============================================================================


def resolve_repo_path(root: Path, value: str) -> Path:
    """Resolve an absolute or repo-relative path from *root*."""
    return di_effect_tooling.repo.paths.resolution.resolve_repo_path(root, value)


def load_toml_payload(path: Path) -> dict:
    """Load a TOML payload if present; return an empty mapping otherwise."""
    return load_optional_toml_mapping(path)


def iter_registry_documents(payload: dict) -> List[dict]:
    """Return registry document rows from current or legacy payload keys."""
    raw = payload.get('documents')
    if not isinstance(raw, list):
        for legacy_key in ('docs', 'entries'):
            fallback = payload.get(legacy_key)
            if isinstance(fallback, list):
                raw = fallback
                break
        else:
            raw = []
    return [dict(item) for item in raw if isinstance(item, dict)]


def load_redirect_entries(path: Path) -> List[Dict[str, str]]:
    """Return normalized redirect entries from ``docs/_meta/redirects.toml``."""
    payload = load_toml_payload(path)
    redirects: List[Dict[str, str]] = []
    for item in payload.get('redirects', []):
        if not isinstance(item, dict):
            continue
        source = di_effect_tooling.repo.paths.strings.normalize_rel_path(str(item.get('from', '')))
        target = di_effect_tooling.repo.paths.strings.normalize_rel_path(str(item.get('to', '')))
        match = str(item.get('match', 'exact')).strip().lower()
        if not source or not target or match not in {'exact', 'prefix'}:
            continue
        redirects.append({'from': source, 'to': target, 'match': match})
    redirects.sort(key=lambda item: (0 if item['match'] == 'exact' else 1, -len(item['from'])))
    return redirects


def resolve_redirect_target(target: str, redirects: Sequence[Mapping[str, str]]) -> str:
    """Resolve a Markdown target through exact/prefix redirects, preserving anchors."""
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
            if item['match'] == 'exact' and file_part == source:
                updated = destination
                break
            if item['match'] == 'prefix' and source and file_part.startswith(source):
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
        current = updated_file + (f'#{current_anchor}' if current_anchor else '')
        hops += 1
    return current


# ============================================================================
# Private Helpers
# ============================================================================


def _split_link_target(target: str) -> Sequence[str]:
    if '#' not in target:
        return target, ''
    file_part, anchor = target.split('#', 1)
    return file_part, anchor
