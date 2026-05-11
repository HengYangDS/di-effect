"""Graphlib compatibility helpers.

Responsibility: Provide graphlib types across supported Python versions.
Usage: Import CycleError and TopologicalSorter instead of direct graphlib imports.
Boundary: Thin stdlib/backport selection only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

# ============================================================================
# Types and Constants
# ============================================================================

CycleError: Any
TopologicalSorter: Any
try:
    _graphlib_runtime = __import__('graphlib')
except ImportError:
    try:
        _graphlib_runtime = __import__('graphlib_backport')
    except ImportError as exc:
        raise ImportError('graphlib_backport is required on Python < 3.9') from exc
globals()['CycleError'] = _graphlib_runtime.CycleError
globals()['TopologicalSorter'] = _graphlib_runtime.TopologicalSorter
