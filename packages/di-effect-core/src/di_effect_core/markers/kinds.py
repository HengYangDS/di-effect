"""Marker kind constants.

Responsibility: Define marker kind identifiers so behavior stays consistent.
Usage: Use to tag parsed parameter specs.
Boundary: No parsing or runtime logic.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'KIND_INJECT',
    'KIND_PARAM',
    'KIND_VALUE',
    'KIND_CONFIG',
    'KIND_UNMARKED',
    'KIND_MISSING',
]

# ============================================================================
# Types and Constants
# ============================================================================

KIND_INJECT = 'inject'
KIND_PARAM = 'param'
KIND_VALUE = 'value'
KIND_CONFIG = 'config'
KIND_UNMARKED = 'unmarked'
KIND_MISSING = 'missing'
