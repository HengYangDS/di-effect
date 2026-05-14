"""Decision graph target lenses.

Responsibility: classify graph targets into package and process-surface review buckets.
Usage: imported by graph rendering and decision trace reporting.
Boundary: target classification only; graph extraction and report rendering stay with their owners.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

# ============================================================================
# Types and Constants
# ============================================================================

PROCESS_SURFACE_ORDER = (
    'Command plane',
    'Tooling automation',
    'DocOS and decision docs',
    'OpenSpec lifecycle',
    'Agent and policy rules',
    'Repository configuration',
    'Proof and tests',
    'Tool bridges',
    'Runtime state',
    'Runtime packages',
    'Other',
)
_PACKAGE_TARGET_PARTS = 2
_PROCESS_SURFACE_PREFIXES = (
    ('Command plane', ('packages/di-effect-cli/',)),
    ('Tooling automation', ('packages/di-effect-tooling/',)),
    (
        'DocOS and decision docs',
        ('docs/_meta/', 'docs/adr/', 'docs/dec/', 'docs/_generated/', 'docs/'),
    ),
    ('OpenSpec lifecycle', ('openspec/',)),
    ('Agent and policy rules', ('rules/',)),
    ('Repository configuration', ('.config/',)),
    ('Proof and tests', ('tests/',)),
    ('Tool bridges', ('tools/', 'scripts/')),
    ('Runtime state', ('var/',)),
    ('Runtime packages', ('packages/',)),
)

# ============================================================================
# Public API
# ============================================================================


def package_target_for_graph_target(target: str) -> Optional[str]:
    """Return the package lens bucket for a graph target."""
    normalized = _normalized_repo_target(target)
    if not normalized.startswith('packages/'):
        return None
    parts = normalized.split('/')
    if len(parts) < _PACKAGE_TARGET_PARTS:
        return None
    return 'packages/{}'.format(parts[1])


def process_surface_for_graph_target(target: str) -> str:
    """Return the process-surface lens bucket for a graph target."""
    normalized = _normalized_repo_target(target)
    if normalized.startswith('di-effect '):
        return 'Command plane'
    for surface, prefixes in _PROCESS_SURFACE_PREFIXES:
        if normalized.startswith(prefixes):
            return surface
    return 'Other'


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_repo_target(target: str) -> str:
    normalized = str(target or '').strip()
    while normalized.startswith('../'):
        normalized = normalized[3:]
    if normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized
