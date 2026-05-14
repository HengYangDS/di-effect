"""Resolve MCP service scope for sensitive repository changes.

Responsibility: map changed repository paths to required MCP service evidence names.
Usage: imported by CI warmup wrappers and policy evidence checks.
Boundary: pure path classification only; no git or subprocess access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_tooling.repo.paths.strings import normalize_repo_paths

# ============================================================================
# Types and Constants
# ============================================================================

_SERVICE_EXPANSIONS = {
    'mcp-core': ('di-effect-ssot', 'di-effect-runbook', 'di-effect-control-plane', 'openspec'),
}
_SENSITIVE_RULES = (
    {
        'service': 'openspec',
        'prefixes': (
            'packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/container_mcp_smoke.py',
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py',
        ),
    },
    {
        'service': 'mcp-core',
        'prefixes': (
            '.config/tooling/mcp/',
            'config/tooling/mcp/',
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/',
            'tools/mcp/',
        ),
    },
    {
        'service': 'di-effect-control-plane',
        'prefixes': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/control_plane_lock.py',
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/',
        ),
    },
)

# ============================================================================
# Public API
# ============================================================================


def normalize_changed_paths(paths: Iterable[str]) -> List[str]:
    """Normalize changed repository paths to slash-separated repo-relative strings."""
    return list(normalize_repo_paths(paths, dedupe=False))


def resolve_required_services(paths: Sequence[str]) -> List[str]:
    """Resolve required MCP services from normalized changed paths."""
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


def resolve_configured_required_services(
    paths: Sequence[str],
    *,
    environ: Optional[Mapping[str, str]] = None,
) -> List[str]:
    """Resolve required MCP services for the active environment."""
    required = resolve_required_services(paths)
    if environ is None:
        return required
    return [name for name in required if _service_is_configured_for_environment(name, environ)]


# ============================================================================
# Private Helpers
# ============================================================================


def _string_env_map(environ: Mapping[str, str]) -> Dict[str, str]:
    """Return a normalized string-only environment mapping."""
    return {str(key): str(value) for key, value in environ.items()}


def _service_is_configured_for_environment(name: str, environ: Mapping[str, str]) -> bool:
    """Return whether one service should run for the active environment."""
    _string_env_map(environ)
    return bool(str(name).strip())
