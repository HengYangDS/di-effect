"""Resolve MCP service scope for sensitive repository changes.

Responsibility: resolve diff-required MCP services and hosted-CI provider gating.
Usage: imported by CI warmup wrappers and policy evidence checks.
Boundary: pure path/env classification; no git, subprocess, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_MCP_ENV
from di_effect_tooling.work_tracking.env_contract import resolve_youtrack_env_config

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_changed_paths',
    'resolve_configured_required_services',
    'resolve_required_services',
]

# ============================================================================
# Types and Constants
# ============================================================================

_SERVICE_EXPANSIONS = {
    'mcp-core': ('di-effect-ssot', 'di-effect-runbook', 'di-effect-agents', 'openspec'),
}
_TRUE_TOKENS = frozenset(('1', 'true', 'yes', 'on'))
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
            'config/tooling/mcp/',
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/',
            'tools/mcp/',
        ),
    },
    {
        'service': 'youtrack',
        'prefixes': (
            'tools/youtrack/',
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


def resolve_configured_required_services(
    paths: Sequence[str],
    *,
    environ: Optional[Mapping[str, str]] = None,
) -> List[str]:
    """Resolve required MCP services and drop hosted-CI services without runtime config.

    Args:
        paths (Sequence[str]): Normalized repository-relative changed paths.
        environ (Optional[Mapping[str, str]]): Environment mapping override.

    Returns:
        List[str]: Required MCP services that are configured for the active environment.
    """
    required = resolve_required_services(paths)
    if not required:
        return []
    env_map = _string_env_map(environ if environ is not None else os.environ)
    return [
        name for name in required if _service_is_configured_for_environment(name, environ=env_map)
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _service_is_configured_for_environment(
    name: str,
    *,
    environ: Mapping[str, str],
) -> bool:
    """Return whether one service should run for the active environment."""
    if str(name).strip() != 'youtrack':
        return True
    if not _is_ci_environment(environ):
        return True
    return bool(resolve_youtrack_env_config(_explicit_youtrack_mcp_env(environ)).mcp_ready)


def _is_ci_environment(environ: Mapping[str, str]) -> bool:
    """Return whether the active environment is a hosted CI context."""
    ci_raw = str(environ.get('CI', '') or '').strip().lower()
    if ci_raw in _TRUE_TOKENS:
        return True
    gitlab_raw = str(environ.get('GITLAB_CI', '') or '').strip().lower()
    if gitlab_raw in _TRUE_TOKENS:
        return True
    return bool(str(environ.get('GITHUB_ACTIONS', '') or '').strip())


def _string_env_map(environ: Mapping[str, str]) -> Dict[str, str]:
    """Return a normalized string-only environment mapping."""
    return {str(key): str(value) for key, value in environ.items()}


def _explicit_youtrack_mcp_env(environ: Mapping[str, str]) -> Dict[str, str]:
    """Return only explicit YouTrack MCP env values.

    Hosted diff-aware smoke treats repo-local or derived YouTrack values as non-authoritative.
    Only explicitly configured MCP env in CI should enable the hosted `youtrack` smoke path.
    """
    return {str(key): str(environ.get(key, '') or '') for key in YOUTRACK_MCP_ENV}
