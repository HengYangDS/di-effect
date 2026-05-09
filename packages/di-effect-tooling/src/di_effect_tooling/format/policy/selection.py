"""Format-selection rules.

Responsibility: evaluate whether repo-relative paths satisfy the loaded format-selection policy.
Usage: import concrete predicates to validate file placement or derive operator guidance.
Boundary: combines loaded policy state with path classification; no filesystem scans.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Set

from . import paths
from . import state

# ============================================================================
# Public API
# ============================================================================


def allowed_prefixes_for_extension(ext: str) -> Set[str]:
    """Return allowed prefixes for an extension."""
    return set(state.EXT_ALLOWLIST.get(ext, set()))


def is_extension_allowed(rel: str, ext: str) -> bool:
    """Return whether the extension is allowed for the path."""
    if ext == '.txt':
        return is_txt_allowed(rel)
    if ext in ('.log', '.jsonl'):
        return paths.is_runtime_artifact_path(rel)
    if ext in state.DISALLOWED_EXTENSIONS:
        return False
    if rel in state.ROOT_ALLOWED_FILES:
        return True
    prefixes = state.EXT_ALLOWLIST.get(ext)
    if not prefixes:
        return True
    return any(rel.startswith(prefix) for prefix in prefixes)


def is_json_allowed(rel: str) -> bool:
    """Return whether JSON is allowed for the path."""
    if rel in state.JSON_ALLOWED_FILES:
        return True
    return any(rel.startswith(prefix) for prefix in state.JSON_ALLOWED_PREFIXES)


def is_txt_allowed(rel: str) -> bool:
    """Return whether plain text is allowed for the path."""
    if rel in state.TXT_ALLOWED_FILES:
        return True
    if rel.startswith('tests/snapshots/'):
        return True
    if paths.is_runtime_artifact_path(rel):
        return True
    if rel.startswith('.config/requirements/'):
        return True
    return rel.endswith('/requirements.txt') and rel.startswith(('packages/', 'tools/'))
