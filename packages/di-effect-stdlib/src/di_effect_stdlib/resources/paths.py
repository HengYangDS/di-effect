"""Resource path builders.

Responsibility: Build canonical resource-relative paths for script packs.
Usage: Use when mapping resource URIs or logical paths to pack files.
Boundary: Pure string shaping with no IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.resources.types import ResourceUri

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_SQL_DIALECT',
    'DDB_RESOURCE_TYPE',
    'DDB_EXTENSION',
    'SCRIPTS_DIR',
    'SQL_RESOURCE_TYPE',
    'SQL_EXTENSION',
    'build_ddb_logical_path',
    'build_ddb_relpath',
    'build_generic_relpath',
    'build_resource_relpath_from_uri',
    'build_sql_logical_path',
    'build_sql_relpath',
]

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPTS_DIR = 'scripts'
SQL_RESOURCE_TYPE = 'sql'
DDB_RESOURCE_TYPE = 'ddb'
SQL_EXTENSION = '.sql'
DDB_EXTENSION = '.dos'
DEFAULT_SQL_DIALECT = 'common'

# ============================================================================
# Public API
# ============================================================================


def build_sql_relpath(
    *,
    name: str,
    dialect: Optional[str] = None,
    scope: Optional[str] = None,
    domain: Iterable[str] = (),
    include_scripts_root: bool = True,
) -> str:
    """Build a SQL script path relative to a pack root.

    Args:
        name (str): Script basename without extension.
        dialect (Optional[str]): Optional SQL dialect segment.
        scope (Optional[str]): Optional scope segment.
        domain (Iterable[str]): Optional domain segments.
        include_scripts_root (bool): Whether to include the scripts root prefix.

    Returns:
        str: Pack-relative SQL script path.
    """
    name_value = normalize_non_empty_str(name, field='name')
    dialect_value = _normalize_optional(dialect, 'dialect')
    scope_value = _normalize_optional(scope, 'scope')
    domain_path = _join_path(*domain)
    if include_scripts_root:
        dialect_value = dialect_value or DEFAULT_SQL_DIALECT
    tail = _join_path(dialect_value, scope_value, domain_path, name_value)
    prefix = (
        _join_path(SCRIPTS_DIR, SQL_RESOURCE_TYPE) if include_scripts_root else SQL_RESOURCE_TYPE
    )
    return _join_path(prefix, tail) + SQL_EXTENSION


def build_ddb_relpath(
    *,
    name: str,
    scope: Optional[str] = None,
    domain: Iterable[str] = (),
    include_scripts_root: bool = True,
) -> str:
    """Build a DolphinDB script path relative to a pack root.

    Args:
        name (str): Script basename without extension.
        scope (Optional[str]): Optional scope segment.
        domain (Iterable[str]): Optional domain segments.
        include_scripts_root (bool): Whether to include the scripts root prefix.

    Returns:
        str: Pack-relative DolphinDB script path.
    """
    name_value = normalize_non_empty_str(name, field='name')
    scope_value = _normalize_optional(scope, 'scope')
    domain_path = _join_path(*domain)
    tail = _join_path(scope_value, domain_path, name_value)
    prefix = (
        _join_path(SCRIPTS_DIR, DDB_RESOURCE_TYPE) if include_scripts_root else DDB_RESOURCE_TYPE
    )
    return _join_path(prefix, tail) + DDB_EXTENSION


def build_generic_relpath(
    *,
    resource_type: str,
    name: str,
    scope: Optional[str] = None,
    domain: Iterable[str] = (),
    include_scripts_root: bool = True,
) -> str:
    """Build a generic resource path relative to a pack root.

    Args:
        resource_type (str): Resource type segment.
        name (str): Resource basename.
        scope (Optional[str]): Optional scope segment.
        domain (Iterable[str]): Optional domain segments.
        include_scripts_root (bool): Whether to include the scripts root prefix.

    Returns:
        str: Pack-relative resource path.
    """
    type_value = normalize_non_empty_str(resource_type, field='type')
    name_value = normalize_non_empty_str(name, field='name')
    scope_value = _normalize_optional(scope, 'scope')
    domain_path = _join_path(*domain)
    tail = _join_path(scope_value, domain_path, name_value)
    if include_scripts_root:
        return _join_path(SCRIPTS_DIR, type_value, tail)
    return _join_path(type_value, tail)


def build_sql_logical_path(
    *,
    name: str,
    dialect: Optional[str] = None,
    scope: Optional[str] = None,
    domain: Iterable[str] = (),
) -> str:
    """Build a SQL logical path for deprecated metadata keys.

    Args:
        name (str): Script basename without extension.
        dialect (Optional[str]): Optional SQL dialect segment.
        scope (Optional[str]): Optional scope segment.
        domain (Iterable[str]): Optional domain segments.

    Returns:
        str: SQL logical path without the scripts root prefix.
    """
    return build_sql_relpath(
        name=name,
        dialect=dialect,
        scope=scope,
        domain=domain,
        include_scripts_root=False,
    )


def build_ddb_logical_path(
    *,
    name: str,
    scope: Optional[str] = None,
    domain: Iterable[str] = (),
) -> str:
    """Build a DolphinDB logical path for deprecated metadata keys.

    Args:
        name (str): Script basename without extension.
        scope (Optional[str]): Optional scope segment.
        domain (Iterable[str]): Optional domain segments.

    Returns:
        str: DolphinDB logical path without the scripts root prefix.
    """
    return build_ddb_relpath(
        name=name,
        scope=scope,
        domain=domain,
        include_scripts_root=False,
    )


def build_resource_relpath_from_uri(uri: ResourceUri) -> str:
    """Build a resource relpath from a parsed URI.

    Args:
        uri (ResourceUri): Parsed resource URI.

    Returns:
        str: Pack-relative resource path.
    """
    resource_type = normalize_non_empty_str(uri.type, field='type')
    if resource_type == SQL_RESOURCE_TYPE:
        return build_sql_relpath(
            name=uri.name,
            dialect=uri.dialect,
            scope=uri.scope,
            domain=uri.domain,
            include_scripts_root=True,
        )
    if resource_type == DDB_RESOURCE_TYPE:
        return build_ddb_relpath(
            name=uri.name,
            scope=uri.scope,
            domain=uri.domain,
            include_scripts_root=True,
        )
    return build_generic_relpath(
        resource_type=resource_type,
        name=uri.name,
        scope=uri.scope,
        domain=uri.domain,
        include_scripts_root=True,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_optional(value: Optional[str], field: str) -> str:
    if value is None:
        return ''
    return normalize_non_empty_str(value, field=field)


def _join_path(*parts: str) -> str:
    cleaned = []
    for part in parts:
        if not part:
            continue
        cleaned.append(str(part).strip('/\\'))
    return '/'.join(cleaned)
