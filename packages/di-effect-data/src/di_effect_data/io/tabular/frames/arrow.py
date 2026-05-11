"""Arrow table helpers.

Responsibility: Construct Arrow tables and adapt assets or Polars frames into Arrow tables.
Usage: Import when a pipeline needs Arrow table construction or Polars-to-Arrow conversion.
Boundary: No file-format IO or orchestration behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import cast

import di_effect_data.io.tabular.assets as tabular_assets
import di_effect_data.io.tabular.dependencies as tabular_dependencies
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import require_callable

# ============================================================================
# Public API
# ============================================================================


def polars_to_arrow(frame: object) -> object:
    """Convert a Polars DataFrame to a PyArrow Table."""
    converter = getattr(frame, 'to_arrow', None)
    converter = require_callable(converter, message='polars DataFrame to_arrow method not found')
    return converter()


def create_arrow_table(
    data: Mapping[str, object],
    *,
    arrow_module: Optional[object] = None,
) -> object:
    """Create a PyArrow Table from a mapping."""
    module = (
        arrow_module if arrow_module is not None else tabular_dependencies.resolve_pyarrow(None)
    )
    if module is None:
        raise DependencyError('pyarrow is required to build an Arrow table')
    table_class = getattr(module, 'Table', None)
    from_pydict = getattr(table_class, 'from_pydict', None) if table_class else None
    from_pydict = require_callable(from_pydict, message='pyarrow Table.from_pydict not found')
    return from_pydict(dict(data))


def asset_to_arrow_table(asset: object, *, arrow_module: Optional[object] = None) -> object:
    """Create a PyArrow Table from a data asset or mapping."""
    payload = tabular_assets.asset_payload(asset)
    if not isinstance(payload, Mapping):
        raise TypeError('asset data must be a mapping for arrow tables')
    return create_arrow_table(cast(Mapping[str, object], payload), arrow_module=arrow_module)
