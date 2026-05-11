"""Tabular optional-dependency resolution helpers.

Responsibility: Resolve optional pandas, polars, and pyarrow dependencies for tabular helpers.
Usage: Import from concrete tabular format or frame modules.
Boundary: Dependency discovery only; no tabular IO or data-model behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import cast

from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_PANDAS
from di_effect_data.runtime.integrations.registry import DEPENDENCY_POLARS
from di_effect_data.runtime.integrations.registry import DEPENDENCY_PYARROW

# ============================================================================
# Types and Constants
# ============================================================================

_PANDAS = data_runtime_optional_dependency(DEPENDENCY_PANDAS)
_POLARS = data_runtime_optional_dependency(DEPENDENCY_POLARS)
_PYARROW = data_runtime_optional_dependency(DEPENDENCY_PYARROW)

# ============================================================================
# Public API
# ============================================================================


def resolve_pandas(module: Optional[object]) -> Optional[object]:
    """Resolve pandas when available."""
    if module is not None:
        return module
    try:
        return cast(object, _PANDAS.require('pandas'))
    except DependencyError:
        return None


def resolve_polars(module: Optional[object]) -> Optional[object]:
    """Resolve polars when available."""
    if module is not None:
        return module
    try:
        return cast(object, _POLARS.require('polars'))
    except DependencyError:
        return None


def resolve_pyarrow(module: Optional[object]) -> Optional[object]:
    """Resolve pyarrow when available."""
    if module is not None:
        return module
    try:
        return cast(object, _PYARROW.require('pyarrow'))
    except DependencyError:
        return None
