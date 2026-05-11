"""Polars frame helpers.

Responsibility: Construct polars dataframe objects and adapt assets into polars frames.
Usage: Import when a pipeline needs polars dataframe construction or Arrow-to-Polars conversion.
Boundary: No file-format IO or orchestration behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_data.io.tabular.assets as tabular_assets
import di_effect_data.io.tabular.dependencies as tabular_dependencies
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import require_callable

# ============================================================================
# Public API
# ============================================================================


def create_polars_frame(
    data: object,
    *,
    schema: Optional[object] = None,
    polars_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a Polars DataFrame from data."""
    module = (
        polars_module if polars_module is not None else tabular_dependencies.resolve_polars(None)
    )
    if module is None:
        raise DependencyError('polars is required to build a DataFrame')
    frame_factory = getattr(module, 'DataFrame', None)
    frame_factory = require_callable(frame_factory, message='polars DataFrame factory not found')
    if schema is not None:
        kwargs = dict(kwargs)
        kwargs.setdefault('schema', schema)
    return frame_factory(data, **kwargs)


def arrow_to_polars(table: object, *, polars_module: Optional[object] = None) -> object:
    """Convert a PyArrow Table to a Polars DataFrame."""
    module = (
        polars_module if polars_module is not None else tabular_dependencies.resolve_polars(None)
    )
    if module is None:
        raise DependencyError('polars is required to convert Arrow tables')
    converter = getattr(module, 'from_arrow', None)
    converter = require_callable(converter, message='polars from_arrow helper not found')
    return converter(table)


def asset_to_polars(
    asset: object,
    *,
    schema: Optional[object] = None,
    polars_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a Polars DataFrame from a data asset or raw payload."""
    payload = tabular_assets.asset_payload(asset)
    return create_polars_frame(payload, schema=schema, polars_module=polars_module, **kwargs)
