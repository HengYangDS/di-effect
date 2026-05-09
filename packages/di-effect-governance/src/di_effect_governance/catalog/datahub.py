"""DataHub adapter helpers.

Responsibility: Adapt dataHub adapter helpers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.boundaries.sdk import call_sdk
from di_effect_compat.runtime.boundaries.sdk import import_sdk
from di_effect_compat.runtime.boundaries.sdk import optional_sdk_attr
from di_effect_compat.runtime.boundaries.sdk import sdk_module_name
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.optional.core import require_callable
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.runtime.integrations.dependencies import governance_integration_available
from di_effect_governance.runtime.integrations.dependencies import require_governance_dependency
from di_effect_governance.runtime.integrations.registry import INTEGRATION_DATAHUB

# ============================================================================
# Public API
# ============================================================================


def datahub_available(*, datahub_module: Optional[object] = None) -> bool:
    """Return whether the DataHub adapter surface is available."""
    if datahub_module is not None:
        return True
    return governance_integration_available(INTEGRATION_DATAHUB)


def datahub_dataset_urn(platform: str, name: str, *, env: str = 'PROD') -> str:
    """Build a DataHub dataset URN."""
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
    schema: Optional[Mapping[str, object]] = None,
    custom_properties: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Build a minimal DataHub payload from a catalog entry."""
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
    schema: Optional[Mapping[str, object]] = None,
    custom_properties: Optional[Mapping[str, object]] = None,
    emitter: Optional[object] = None,
    emitter_factory: Optional[object] = None,
    datahub_module: Optional[object] = None,
    emit_mce: Optional[bool] = None,
    **emitter_kwargs: object,
) -> Mapping[str, object]:
    """Emit a DataHub catalog payload using a provided emitter."""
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
        module = require_governance_dependency(
            INTEGRATION_DATAHUB,
            feature='datahub',
            label='datahub',
            module=datahub_module,
        )
        mce = _build_datahub_mce(
            entry,
            platform=normalize_non_empty_str(payload['platform'], field='platform'),
            env=normalize_non_empty_str(payload['env'], field='env'),
            platform_instance=normalize_optional_str(
                payload.get('platform_instance'),
                field='platform_instance',
            ),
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
    """Return asset name."""
    return normalize_non_empty_str(asset.name, field='asset')


def _build_datahub_mce(
    entry: CatalogEntry,
    *,
    platform: str,
    env: str,
    platform_instance: Optional[str],
    schema: Optional[Mapping[str, object]],
    custom_properties: Optional[Mapping[str, object]],
    datahub_module: object,
) -> object:
    """Build datahub mce."""
    _ = schema
    asset_name = _asset_name(entry.asset)
    metadata = dict(entry.metadata)
    metadata.update(entry.asset.metadata)
    if custom_properties:
        metadata.update(custom_properties)
    metadata_str = {str(key): str(value) for key, value in metadata.items() if value is not None}

    try:
        module_name = sdk_module_name(datahub_module)
        mce_builder = import_sdk(f'{module_name}.emitter.mce_builder', label='datahub')
        schema_classes = import_sdk(f'{module_name}.metadata.schema_classes', label='datahub')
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
    emitter: Optional[object],
    emitter_factory: Optional[object],
    datahub_module: Optional[object],
    emitter_kwargs: Mapping[str, object],
) -> object:
    """Resolve datahub emitter."""
    if emitter is not None:
        return emitter
    if emitter_factory is not None:
        return call_sdk(emitter_factory)
    emitter_params = dict(emitter_kwargs)
    module_name = sdk_module_name(datahub_module) if datahub_module is not None else ''
    should_map_server = datahub_module is None or module_name.startswith('datahub')
    if should_map_server and 'server' in emitter_params and 'gms_server' not in emitter_params:
        emitter_params['gms_server'] = emitter_params.pop('server')
    module = require_governance_dependency(
        INTEGRATION_DATAHUB,
        feature='datahub',
        label='datahub',
        module=datahub_module,
    )
    module_name = sdk_module_name(module)
    emitter_module = optional_sdk_attr(module, 'emitter')
    if emitter_module is None:
        try:
            emitter_module = import_sdk(f'{module_name}.emitter', label='datahub')
        except ImportError:
            emitter_module = None
    rest_emitter = (
        optional_sdk_attr(emitter_module, 'rest_emitter') if emitter_module is not None else None
    )
    if rest_emitter is None:
        try:
            rest_emitter = import_sdk(f'{module_name}.emitter.rest_emitter', label='datahub')
        except ImportError:
            rest_emitter = None

    candidates: Tuple[object, ...] = (
        optional_sdk_attr(rest_emitter, 'DataHubRestEmitter'),
        optional_sdk_attr(rest_emitter, 'DatahubRestEmitter'),
        optional_sdk_attr(emitter_module, 'DataHubRestEmitter'),
        optional_sdk_attr(emitter_module, 'DatahubRestEmitter'),
        optional_sdk_attr(module, 'DataHubRestEmitter'),
        optional_sdk_attr(module, 'DatahubRestEmitter'),
    )
    for candidate in candidates:
        if callable(candidate):
            return call_sdk(candidate, **emitter_params)
    raise AttributeError('DatahubRestEmitter not found')
