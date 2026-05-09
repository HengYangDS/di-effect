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
            'openspec/',
            'packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/toolchain_probe.py',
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
