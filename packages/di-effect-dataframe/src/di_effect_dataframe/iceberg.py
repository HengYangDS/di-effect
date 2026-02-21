"""Iceberg helpers.

Responsibility: Provide minimal helpers for PyIceberg catalogs and tables.
Usage: Use to load Iceberg tables and run scans.
Boundary: No catalog lifecycle management or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_PYICEBERG = optional('pyiceberg')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'iceberg_scan_to_arrow',
    'iceberg_scan_to_pandas',
    'load_iceberg_catalog',
    'load_iceberg_table',
    'load_iceberg_table_from_metadata',
    'scan_iceberg_table',
]

# ============================================================================
# Public API
# ============================================================================


def load_iceberg_catalog(
    name: str,
    *,
    config: Optional[Mapping[str, object]] = None,
    module: Optional[object] = None,
) -> object:
    """Load a PyIceberg catalog."""
    name = normalize_non_empty_str(name, field='catalog')
    pyiceberg = _resolve_pyiceberg(module)
    catalog_module = getattr(pyiceberg, 'catalog', None)
    loader = getattr(catalog_module, 'load_catalog', None) if catalog_module else None
    if not callable(loader):
        raise AttributeError('pyiceberg.catalog.load_catalog not found')  # noqa: TRY004
    return loader(name, **dict(config or {}))


def load_iceberg_table(
    identifier: Any,
    *,
    catalog: Optional[object] = None,
    catalog_name: str = 'default',
    catalog_config: Optional[Mapping[str, object]] = None,
    module: Optional[object] = None,
) -> object:
    """Load a PyIceberg table from a catalog."""
    if isinstance(identifier, str):
        identifier = normalize_non_empty_str(identifier, field='identifier')
    if catalog is None:
        catalog = load_iceberg_catalog(
            catalog_name,
            config=catalog_config,
            module=module,
        )
    loader = getattr(catalog, 'load_table', None)
    if not callable(loader):
        raise AttributeError('catalog.load_table not found')  # noqa: TRY004
    return loader(identifier)


def load_iceberg_table_from_metadata(
    metadata_path: str,
    *,
    module: Optional[object] = None,
) -> object:
    """Load a static Iceberg table from metadata JSON."""
    metadata_path = normalize_non_empty_str(metadata_path, field='metadata_path')
    pyiceberg = _resolve_pyiceberg(module)
    table_module = getattr(pyiceberg, 'table', None)
    static_table = getattr(table_module, 'StaticTable', None) if table_module else None
    loader = getattr(static_table, 'from_metadata', None) if static_table else None
    if not callable(loader):
        raise AttributeError('pyiceberg.table.StaticTable.from_metadata not found')  # noqa: TRY004
    return loader(metadata_path)


def scan_iceberg_table(
    table: object,
    *,
    row_filter: Optional[object] = None,
    selected_fields: Optional[Sequence[str]] = None,
    limit: Optional[int] = None,
) -> object:
    """Create a table scan for an Iceberg table."""
    scanner = getattr(table, 'scan', None)
    if not callable(scanner):
        raise AttributeError('table.scan not found')  # noqa: TRY004
    kwargs = {}
    if row_filter is not None:
        kwargs['row_filter'] = row_filter
    if selected_fields is not None:
        kwargs['selected_fields'] = list(selected_fields)
    if limit is not None:
        kwargs['limit'] = int(limit)
    return scanner(**kwargs)


def iceberg_scan_to_arrow(scan: object) -> object:
    """Materialize an Iceberg scan as a PyArrow table."""
    to_arrow = getattr(scan, 'to_arrow', None)
    if not callable(to_arrow):
        raise AttributeError('scan.to_arrow not found')  # noqa: TRY004
    return to_arrow()


def iceberg_scan_to_pandas(scan: object) -> object:
    """Materialize an Iceberg scan as a pandas DataFrame."""
    to_pandas = getattr(scan, 'to_pandas', None)
    if not callable(to_pandas):
        raise AttributeError('scan.to_pandas not found')  # noqa: TRY004
    return to_pandas()


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_pyiceberg(module: Optional[object]) -> object:
    """Resolve pyiceberg."""
    if module is not None:
        return module
    return _PYICEBERG.require('di_effect_dataframe.iceberg')
