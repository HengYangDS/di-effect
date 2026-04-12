"""Resolve MCP service scope for sensitive repository changes.

Responsibility: map changed repository paths to required MCP service evidence names.
Usage: imported by CI warmup wrappers and policy evidence checks.
Boundary: pure path classification only; no git or subprocess access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import List
from typing import Sequence
from typing import Set

from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = ['normalize_changed_paths', 'resolve_required_services']

# ============================================================================
# Types and Constants
# ============================================================================

_SERVICE_EXPANSIONS = {
    'mcp-core': ('di-effect-ssot', 'di-effect-runbook', 'di-effect-agents', 'openspec'),
}
_SENSITIVE_RULES = (
    {
        'service': 'openspec',
        'prefixes': (
            'openspec/',
            'scripts/run/run_spec_toolchain_probe.py',
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py',
            'docs/guides/reference/spec-workflow.md',
        ),
    },
    {
        'service': 'mcp-core',
        'prefixes': (
            '.config/tooling/mcp/',
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/',
            'tools/mcp/',
        ),
    },
    {
        'service': 'youtrack',
        'prefixes': (
            'tools/youtrack/',
            'scripts/run/run_youtrack_',
            'scripts/run/run_work_tracking_',
            'scripts/checks/check_work_tracking_control_plane_lock.py',
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/',
        ),
    },
)

# ============================================================================
# Public API
# ============================================================================


def normalize_changed_paths(paths: Iterable[str]) -> List[str]:
    """Normalize changed repository paths to slash-separated repo-relative strings.

    Args:
        paths (Iterable[str]): Candidate repository-relative paths.

    Returns:
        List[str]: Normalized non-empty slash-separated repository paths.
    """
    normalized: List[str] = []
    for path in paths:
        item = normalize_slash_path(path).lstrip('./')
        if item:
            normalized.append(item)
    return normalized


def resolve_required_services(paths: Sequence[str]) -> List[str]:
    """Resolve required MCP services from normalized changed paths.

    Args:
        paths (Sequence[str]): Normalized repository-relative changed paths.

    Returns:
        List[str]: Sorted required MCP service names for the changed scope.
    """
    requested: Set[str] = set()
    for path in paths:
        for rule in _SENSITIVE_RULES:
            prefixes = tuple(str(item) for item in rule.get('prefixes', ()))
            if path.startswith(prefixes):
                requested.add(str(rule['service']))
    expanded: Set[str] = set()
    for name in sorted(requested):
        aliases = _SERVICE_EXPANSIONS.get(name)
        if aliases:
            expanded.update(str(item) for item in aliases)
        else:
            expanded.add(name)
    return sorted(expanded)
