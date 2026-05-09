"""Canonical compiled-source builders for data-platform hot-path projections.

Responsibility: compile example hot-path scenarios once before provider projection.
Usage: import from tool entrypoints and focused tests.
Boundary: scenario assembly and orchestration compilation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource

# ============================================================================
# Public API
# ============================================================================


def build_hot_path_l1_skeleton_compiled_source(
    *,
    data_map_path: Optional[Path] = None,
) -> CompiledOrchestrationSource:
    """Return one compiled source for the hot-path L1 skeleton scenario."""
    from examples.solutions.data_platform.hot_path import build_hot_path_l1_skeleton_spec

    return compile_orchestration_source(
        build_hot_path_l1_skeleton_spec(data_map_path=data_map_path),
        None,
    )


def build_hot_path_reconcile_compiled_source(
    *,
    data_map_path: Optional[Path] = None,
) -> CompiledOrchestrationSource:
    """Return one compiled source for the hot-path reconcile scenario."""
    from examples.solutions.data_platform.hot_path import build_hot_path_reconcile_spec

    return compile_orchestration_source(
        build_hot_path_reconcile_spec(data_map_path=data_map_path),
        None,
    )
