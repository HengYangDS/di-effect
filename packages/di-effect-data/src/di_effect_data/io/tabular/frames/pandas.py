"""Pandas frame helpers.

Responsibility: Construct pandas dataframe objects for tabular workflows.
Usage: Import when a pipeline needs a pandas dataframe factory.
Boundary: No file-format IO or orchestration behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_data.io.tabular.dependencies as tabular_dependencies
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import require_callable

# ============================================================================
# Public API
# ============================================================================


def create_pandas_frame(
    data: object,
    *,
    pandas_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a pandas DataFrame from data."""
    module = (
        pandas_module if pandas_module is not None else tabular_dependencies.resolve_pandas(None)
    )
    if module is None:
        raise DependencyError('pandas is required to build a DataFrame')
    frame_class = getattr(module, 'DataFrame', None)
    frame_class = require_callable(frame_class, message='pandas DataFrame class not found')
    return frame_class(data, **kwargs)
