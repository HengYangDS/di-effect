"""Format-policy path classification helpers.

Responsibility: classify repo-relative paths by structural role under the active format policy.
Usage: import path predicates when callers need shape-based reasoning before selection checks.
Boundary: pure path classification plus reads against loaded format-policy state.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from . import state

# ============================================================================
# Public API
# ============================================================================


def is_tool_bound_prefix(rel: str) -> bool:
    """Return whether the path is under a tool-bound prefix."""
    return any(rel.startswith(prefix) for prefix in state.TOOL_PREFIXES)


def is_runtime_artifact_path(rel: str) -> bool:
    """Return whether the path is a runtime-artifact location."""
    return rel.startswith('var/')


def is_schema_path(rel: str) -> bool:
    """Return True when the path looks like a schema artifact."""
    return rel.endswith('.schema.json') or '/schema/' in rel


def is_lock_path(rel: str) -> bool:
    """Return True when the path looks like a lock artifact."""
    return rel.endswith('.lock.json') or 'lock' in Path(rel).name


def is_test_path(rel: str) -> bool:
    """Return True when the path looks like a test artifact."""
    return rel.startswith('tests/') or '/tests/' in rel
