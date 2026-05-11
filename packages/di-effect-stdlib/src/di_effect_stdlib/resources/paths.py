"""Resource path builders.

Responsibility: Build canonical resource-relative paths for pack payloads.
Usage: Use when mapping resource URIs to pack files.
Boundary: Pure string shaping with no IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.resources.model.uri import ResourceUri

# ============================================================================
# Types and Constants
# ============================================================================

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
) -> str:
    """Build a SQL resource path relative to a pack root."""
    name_value = normalize_non_empty_str(name, field='name')
    dialect_value = _normalize_optional(dialect, 'dialect') or DEFAULT_SQL_DIALECT
    scope_value = _normalize_optional(scope, 'scope')
    domain_path = _join_path(*domain)
    tail = _join_path(dialect_value, scope_value, domain_path, name_value)
    return _join_path(SQL_RESOURCE_TYPE, tail) + SQL_EXTENSION


def build_ddb_relpath(
    *,
    name: str,
    scope: Optional[str] = None,
    domain: Iterable[str] = (),
) -> str:
    """Build a DolphinDB resource path relative to a pack root."""
    name_value = normalize_non_empty_str(name, field='name')
    scope_value = _normalize_optional(scope, 'scope')
    domain_path = _join_path(*domain)
    tail = _join_path(scope_value, domain_path, name_value)
    return _join_path(DDB_RESOURCE_TYPE, tail) + DDB_EXTENSION


def build_generic_relpath(
    *,
    resource_type: str,
    name: str,
    scope: Optional[str] = None,
    domain: Iterable[str] = (),
) -> str:
    """Build a generic resource path relative to a pack root."""
    type_value = normalize_non_empty_str(resource_type, field='type')
    name_value = normalize_non_empty_str(name, field='name')
    scope_value = _normalize_optional(scope, 'scope')
    domain_path = _join_path(*domain)
    tail = _join_path(scope_value, domain_path, name_value)
    return _join_path(type_value, tail)


def build_resource_relpath_from_uri(uri: ResourceUri) -> str:
    """Build a resource relpath from a parsed URI."""
    resource_type = normalize_non_empty_str(uri.type, field='type')
    if resource_type == SQL_RESOURCE_TYPE:
        return build_sql_relpath(
            name=uri.name,
            dialect=uri.dialect,
            scope=uri.scope,
            domain=uri.domain,
        )
    if resource_type == DDB_RESOURCE_TYPE:
        return build_ddb_relpath(
            name=uri.name,
            scope=uri.scope,
            domain=uri.domain,
        )
    return build_generic_relpath(
        resource_type=resource_type,
        name=uri.name,
        scope=uri.scope,
        domain=uri.domain,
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
