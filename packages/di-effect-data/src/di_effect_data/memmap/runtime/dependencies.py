"""Memmap dependency helpers.

Responsibility: Resolve optional dependencies for memmap support.
Usage: Use to require numpy when memmap is enabled.
Boundary: Does not orchestrate pipelines or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_NUMPY

# ============================================================================
# Types and Constants
# ============================================================================

_NUMPY = data_runtime_optional_dependency(DEPENDENCY_NUMPY)

# ============================================================================
# Public API
# ============================================================================


def require_numpy(module: Optional[object]) -> DynamicValue:
    """Require numpy for memmap support."""
    if module is not None:
        return as_dynamic(module)
    try:
        return _NUMPY.require('numpy')
    except (DependencyError, RuntimeError) as exc:
        raise DependencyError('numpy is required for memmap support') from exc
