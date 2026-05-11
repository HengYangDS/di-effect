"""OpenMetadata adapter helpers.

Responsibility: build and emit normalized OpenMetadata table payloads from catalog entries.
Usage: import when a governance workflow needs to sync table metadata to OpenMetadata.
Boundary: payload projection and client-method dispatch only; no service lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.boundaries.sdk import call_sdk
from di_effect_compat.runtime.boundaries.sdk import import_sdk
from di_effect_compat.runtime.boundaries.sdk import optional_sdk_attr
from di_effect_compat.runtime.boundaries.sdk import sdk_module_name
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.runtime.integrations.dependencies import require_governance_dependency
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OPENMETADATA

# ============================================================================
# Public API
# ============================================================================


def openmetadata_table_fqn(
    service: str,
    database: str,
    schema: str,
    table: str,
) -> str:
    """Return an OpenMetadata table fully-qualified name."""
    parts = (
        normalize_non_empty_str(service, field='service'),
        normalize_non_empty_str(database, field='database'),
        normalize_non_empty_str(schema, field='schema'),
        normalize_non_empty_str(table, field='table'),
    )
    return '.'.join(parts)


def build_openmetadata_table_payload(
    entry: CatalogEntry,
    *,
    service: str,
    database: str,
    schema_name: str = 'default',
    custom_properties: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Build a normalized OpenMetadata table payload from a catalog entry."""
    asset_name = _asset_name(entry.asset)
    metadata = dict(entry.metadata)
    metadata.update(entry.asset.metadata)
    if custom_properties:
        metadata.update(custom_properties)
    service_name = normalize_non_empty_str(service, field='service')
    database_name = normalize_non_empty_str(database, field='database')
    schema_value = normalize_non_empty_str(schema_name, field='schema_name')
    return {
        'fullyQualifiedName': openmetadata_table_fqn(
            service_name,
            database_name,
            schema_value,
            asset_name,
        ),
        'name': asset_name,
        'service': service_name,
        'database': database_name,
        'databaseSchema': schema_value,
        'description': entry.description,
        'owner': entry.asset.owner,
        'tags': list(entry.asset.tags),
        'schema': dict(entry.schema or {}),
        'extension': metadata,
    }


def emit_openmetadata_table(
    entry: CatalogEntry,
    *,
    service: str,
    database: str,
    schema_name: str = 'default',
    custom_properties: Optional[Mapping[str, object]] = None,
    client: Optional[object] = None,
    client_factory: Optional[object] = None,
    openmetadata_module: Optional[object] = None,
    **client_kwargs: object,
) -> Mapping[str, object]:
    """Emit an OpenMetadata table payload using a provided or SDK-created client."""
    payload = build_openmetadata_table_payload(
        entry,
        service=service,
        database=database,
        schema_name=schema_name,
        custom_properties=custom_properties,
    )
    active_client = _resolve_openmetadata_client(
        client=client,
        client_factory=client_factory,
        openmetadata_module=openmetadata_module,
        client_kwargs=client_kwargs,
    )
    emit = _resolve_emit_method(active_client)
    try:
        call_sdk(emit, payload)
    except TypeError:
        call_sdk(emit, entity=payload)
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _asset_name(asset: DataAssetRef) -> str:
    """Return asset name."""
    return normalize_non_empty_str(asset.name, field='asset')


def _resolve_openmetadata_client(
    *,
    client: Optional[object],
    client_factory: Optional[object],
    openmetadata_module: Optional[object],
    client_kwargs: Mapping[str, object],
) -> object:
    """Resolve an OpenMetadata client from explicit inputs or the optional SDK."""
    if client is not None:
        return client
    if client_factory is not None:
        return call_sdk(client_factory)
    module = require_governance_dependency(
        INTEGRATION_OPENMETADATA,
        feature='openmetadata',
        label='openmetadata',
        module=openmetadata_module,
    )
    candidates = _client_factories(module)
    for candidate in candidates:
        if callable(candidate):
            return call_sdk(candidate, **dict(client_kwargs))
    raise AttributeError('OpenMetadata client not found')


def _client_factories(module: object) -> Tuple[object, ...]:
    """Return candidate OpenMetadata client factories."""
    ometa_api = optional_sdk_attr(module, 'ometa_api')
    if ometa_api is None:
        module_name = sdk_module_name(module)
        if module_name:
            try:
                ometa_api = import_sdk(
                    f'{module_name}.ingestion.ometa.ometa_api',
                    label='openmetadata',
                )
            except ImportError:
                ometa_api = None
    return (
        optional_sdk_attr(module, 'OpenMetadata'),
        optional_sdk_attr(ometa_api, 'OpenMetadata'),
    )


def _resolve_emit_method(client: object) -> Callable[..., object]:
    """Return the best OpenMetadata metadata-upsert method exposed by a client."""
    candidates = (
        getattr(client, 'create_or_update', None),
        getattr(client, 'create_or_update_by_name', None),
        getattr(client, 'create_or_update_table', None),
        getattr(client, 'emit', None),
    )
    for candidate in candidates:
        if callable(candidate):
            return require_callable(candidate, message='OpenMetadata emit method not callable')
    raise AttributeError('OpenMetadata emit method not callable')
