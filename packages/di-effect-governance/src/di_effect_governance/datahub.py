"""DataHub adapter helpers.

Responsibility: Adapt dataHub adapter helpers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Any
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_core.optional.core import require_optional
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import CatalogEntry

# ============================================================================
# Dependency Guard
# ============================================================================

_DATAHUB = optional('acryl-datahub', import_path='datahub')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_datahub_catalog_payload',
    'datahub_dataset_urn',
    'emit_datahub_catalog',
]

# ============================================================================
# Public API
# ============================================================================


def datahub_dataset_urn(platform: str, name: str, *, env: str = 'PROD') -> str:
    """Build a DataHub dataset URN.

    Args:
        platform (str): Input platform.
        name (str): Item name.
        env (str): Input env.

    Returns:
        str: Computed result.
    """
    platform_name = normalize_non_empty_str(platform, field='platform')
    dataset_name = normalize_non_empty_str(name, field='name')
    env_name = normalize_non_empty_str(env, field='env')
    return f'urn:li:dataset:(urn:li:dataPlatform:{platform_name},{dataset_name},{env_name})'


def build_datahub_catalog_payload(
    entry: CatalogEntry,
    *,
    platform: str,
    env: str = 'PROD',
    platform_instance: Optional[str] = None,
    schema: Optional[Mapping[str, Any]] = None,
    custom_properties: Optional[Mapping[str, Any]] = None,
) -> Mapping[str, Any]:
    """Build a minimal DataHub payload from a catalog entry.

    Args:
        entry (CatalogEntry): Input entry.
        platform (str): Input platform.
        env (str): Input env.
        platform_instance (Optional[str]): Input platform instance.
        schema (Optional[Mapping[str, Any]]): Input schema.
        custom_properties (Optional[Mapping[str, Any]]): Input custom properties.

    Returns:
        Mapping[str, Any]: Computed result.
    """
    asset_name = _asset_name(entry.asset)
    urn = datahub_dataset_urn(platform, asset_name, env=env)
    metadata = dict(entry.metadata)
    metadata.update(entry.asset.metadata)
    if custom_properties:
        metadata.update(custom_properties)
    payload = {
        'urn': urn,
        'platform': normalize_non_empty_str(platform, field='platform'),
        'env': normalize_non_empty_str(env, field='env'),
        'name': asset_name,
        'description': entry.description,
        'owner': entry.asset.owner,
        'tags': list(entry.asset.tags),
        'schema': dict(schema or entry.schema or {}),
        'metadata': metadata,
    }
    if platform_instance:
        payload['platform_instance'] = normalize_non_empty_str(
            platform_instance, field='platform_instance'
        )
    return payload


def emit_datahub_catalog(
    entry: CatalogEntry,
    *,
    platform: str,
    env: str = 'PROD',
    platform_instance: Optional[str] = None,
    schema: Optional[Mapping[str, Any]] = None,
    custom_properties: Optional[Mapping[str, Any]] = None,
    emitter: Optional[Any] = None,
    emitter_factory: Optional[Any] = None,
    datahub_module: Optional[Any] = None,
    emit_mce: Optional[bool] = None,
    **emitter_kwargs: Any,
) -> Mapping[str, Any]:
    """Emit a DataHub catalog payload using a provided emitter.

    Args:
        entry (CatalogEntry): Input entry.
        platform (str): Input platform.
        env (str): Input env.
        platform_instance (Optional[str]): Input platform instance.
        schema (Optional[Mapping[str, Any]]): Input schema.
        custom_properties (Optional[Mapping[str, Any]]): Input custom properties.
        emitter (Optional[Any]): Input emitter.
        emitter_factory (Optional[Any]): Input emitter factory.
        datahub_module (Optional[Any]): Input datahub module.
        emit_mce (Optional[bool]): Input emit mce.
        **emitter_kwargs (Any): Input emitter kwargs.

    Returns:
        Mapping[str, Any]: Computed result.
    """
    payload = build_datahub_catalog_payload(
        entry,
        platform=platform,
        env=env,
        platform_instance=platform_instance,
        schema=schema,
        custom_properties=custom_properties,
    )
    active_emitter = _resolve_datahub_emitter(
        emitter=emitter,
        emitter_factory=emitter_factory,
        datahub_module=datahub_module,
        emitter_kwargs=emitter_kwargs,
    )
    emit = getattr(active_emitter, 'emit', None)
    emit = require_callable(emit, message='DataHub emitter emit method not callable')
    if emit_mce is None:
        emit_mce = emitter is None and emitter_factory is None and datahub_module is None
    if emit_mce:
        module = require_optional(
            _DATAHUB, feature='datahub', label='datahub', module=datahub_module
        )
        mce = _build_datahub_mce(
            entry,
            platform=payload['platform'],
            env=payload['env'],
            platform_instance=payload.get('platform_instance'),
            schema=schema,
            custom_properties=custom_properties,
            datahub_module=module,
        )
        emit(mce)
    else:
        emit(payload)
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _asset_name(asset: DataAssetRef) -> str:
    """Return asset name.

    Args:
        asset (DataAssetRef): Input asset.

    Returns:
        str: Computed result.
    """
    return normalize_non_empty_str(asset.name, field='asset')


def _build_datahub_mce(
    entry: CatalogEntry,
    *,
    platform: str,
    env: str,
    platform_instance: Optional[str],
    schema: Optional[Mapping[str, Any]],
    custom_properties: Optional[Mapping[str, Any]],
    datahub_module: Any,
) -> Any:
    """Build datahub mce.

    Args:
        entry (CatalogEntry): Input entry.
        platform (str): Input platform.
        env (str): Input env.
        platform_instance (Optional[str]): Input platform instance.
        schema (Optional[Mapping[str, Any]]): Input schema.
        custom_properties (Optional[Mapping[str, Any]]): Input custom properties.
        datahub_module (Any): Input datahub module.

    Returns:
        Any: Computed result.

    Raises:
        AttributeError: Raised when the operation fails.
    """
    _ = schema
    asset_name = _asset_name(entry.asset)
    metadata = dict(entry.metadata)
    metadata.update(entry.asset.metadata)
    if custom_properties:
        metadata.update(custom_properties)
    metadata_str = {str(key): str(value) for key, value in metadata.items() if value is not None}

    try:
        mce_builder = cast(
            Any,
            importlib.import_module(f'{datahub_module.__name__}.emitter.mce_builder'),
        )
        schema_classes = cast(
            Any,
            importlib.import_module(f'{datahub_module.__name__}.metadata.schema_classes'),
        )
    except ImportError as exc:
        raise AttributeError(f'Failed to import datahub schema classes: {exc}') from exc

    if platform_instance:
        urn = mce_builder.make_dataset_urn_with_platform_instance(
            platform,
            asset_name,
            env,
            platform_instance,
        )
    else:
        urn = mce_builder.make_dataset_urn(platform, asset_name, env)

    properties = schema_classes.DatasetPropertiesClass(
        name=asset_name,
        description=entry.description,
        customProperties=metadata_str or None,
    )
    snapshot = schema_classes.DatasetSnapshotClass(
        urn=urn,
        aspects=[properties],
    )
    return schema_classes.MetadataChangeEventClass(proposedSnapshot=snapshot)


def _resolve_datahub_emitter(
    *,
    emitter: Optional[Any],
    emitter_factory: Optional[Any],
    datahub_module: Optional[Any],
    emitter_kwargs: Mapping[str, Any],
) -> Any:
    """Resolve datahub emitter.

    Args:
        emitter (Optional[Any]): Input emitter.
        emitter_factory (Optional[Any]): Input emitter factory.
        datahub_module (Optional[Any]): Input datahub module.
        emitter_kwargs (Mapping[str, Any]): Input emitter kwargs.

    Returns:
        Any: Computed result.

    Raises:
        AttributeError: Raised when the operation fails.
    """
    if emitter is not None:
        return emitter
    if emitter_factory is not None:
        return emitter_factory()
    emitter_params = dict(emitter_kwargs)
    module_name = getattr(datahub_module, '__name__', '') if datahub_module is not None else ''
    should_map_server = datahub_module is None or module_name.startswith('datahub')
    if should_map_server and 'server' in emitter_params and 'gms_server' not in emitter_params:
        emitter_params['gms_server'] = emitter_params.pop('server')
    module = require_optional(_DATAHUB, feature='datahub', label='datahub', module=datahub_module)
    emitter_module = getattr(module, 'emitter', None)
    if emitter_module is None:
        try:
            emitter_module = importlib.import_module(f'{module.__name__}.emitter')
        except ImportError:
            emitter_module = None
    rest_emitter = (
        getattr(emitter_module, 'rest_emitter', None) if emitter_module is not None else None
    )
    if rest_emitter is None:
        try:
            rest_emitter = importlib.import_module(f'{module.__name__}.emitter.rest_emitter')
        except ImportError:
            rest_emitter = None

    candidates: Tuple[Any, ...] = (
        getattr(rest_emitter, 'DataHubRestEmitter', None),
        getattr(rest_emitter, 'DatahubRestEmitter', None),
        getattr(emitter_module, 'DataHubRestEmitter', None),
        getattr(emitter_module, 'DatahubRestEmitter', None),
        getattr(module, 'DataHubRestEmitter', None),
        getattr(module, 'DatahubRestEmitter', None),
    )
    for candidate in candidates:
        if callable(candidate):
            return candidate(**emitter_params)
    raise AttributeError('DatahubRestEmitter not found')
