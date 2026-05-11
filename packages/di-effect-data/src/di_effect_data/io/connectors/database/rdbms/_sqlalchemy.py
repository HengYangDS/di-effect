"""SQLAlchemy executor resolution helpers for RDBMS connectors.

Responsibility: Resolve an executor from metadata for one RDBMS operation.
Usage: Internal to `rdbms.source` and `rdbms.sink`.
Boundary: No SQL execution or sqlite fallback behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_adapters.database.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_adapters.database.sqlalchemy.execution import create_sqlalchemy_executor
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.access import resolve_params

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_sqlalchemy_executor(
    metadata: Mapping[str, object],
    *,
    params_field: str,
    uri_field: str,
    sqlalchemy_module: Optional[object] = None,
) -> Optional[object]:
    """Resolve one SQLAlchemy-backed executor when metadata provides a URL."""
    params = resolve_params(metadata, params_field)
    url = metadata.get(uri_field) or params.get('url')
    if not url:
        return None
    engine_kwargs = params.get('engine_kwargs', {})
    if engine_kwargs and not isinstance(engine_kwargs, Mapping):
        message = f'{params_field}.engine_kwargs must be a mapping'
        raise TypeError(message)
    engine = create_sqlalchemy_engine(
        normalize_non_empty_str(url, field=uri_field),
        module=sqlalchemy_module,
        **(dict(engine_kwargs) if isinstance(engine_kwargs, Mapping) else {}),
    )
    return create_sqlalchemy_executor(engine, module=sqlalchemy_module)
