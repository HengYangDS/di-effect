"""Shared defaults for architecture diagram artifact paths.

Responsibility: Provide canonical diagram artifact path constants.
Usage: Import constants instead of hard-coded diagrams artifact strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DIAGRAMS_ARTIFACTS_ROOT',
    'DIAGRAMS_GRIMP_DIR',
    'DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON',
    'DIAGRAMS_PYAN_CALL_GRAPH_DOT',
    'DIAGRAMS_PYAN_DIR',
    'DIAGRAMS_PYREVERSE_DIR',
]

# ============================================================================
# Types and Constants
# ============================================================================

DIAGRAMS_ARTIFACTS_ROOT = 'var/artifacts/diagrams'

DIAGRAMS_GRIMP_DIR = DIAGRAMS_ARTIFACTS_ROOT + '/grimp'
DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON = DIAGRAMS_GRIMP_DIR + '/import-graph.json'

DIAGRAMS_PYAN_DIR = DIAGRAMS_ARTIFACTS_ROOT + '/pyan'
DIAGRAMS_PYAN_CALL_GRAPH_DOT = DIAGRAMS_PYAN_DIR + '/call-graph.dot'

DIAGRAMS_PYREVERSE_DIR = DIAGRAMS_ARTIFACTS_ROOT + '/pyreverse'
