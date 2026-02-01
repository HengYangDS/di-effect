"""DataHub adapter helpers."""

from typing import Any
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional
from di_effect_core.optional import require_optional

from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import CatalogEntry

DATAHUB = optional('acryl-datahub', import_path='datahub')

__all__ = [
    'build_datahub_catalog_payload',
    'datahub_dataset_urn',
    'emit_datahub_catalog',
]


def datahub_dataset_urn(platform: str, name: str, *, env: str = 'PROD') -> str:
    """Build a DataHub dataset URN."""
    platform_name = normalize_non_empty_str(platform, field='platform')
    dataset_name = normalize_non_empty_str(name, field='name')
    env_name = normalize_non_empty_str(env, field='env')
    return f'urn:li:dataset:(urn:li:dataPlatform:{platform_name},{dataset_name},{env_name})'


def _asset_name(asset: DataAssetRef) -> str:
    return normalize_non_empty_str(asset.name, field='asset')


def build_datahub_catalog_payload(
    entry: CatalogEntry,
    *,
    platform: str,
    env: str = 'PROD',
    platform_instance: Optional[str] = None,
    schema: Optional[Mapping[str, Any]] = None,
    custom_properties: Optional[Mapping[str, Any]] = None,
) -> Mapping[str, Any]:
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
        payload['platform_instance'] = normalize_non_empty_str(platform_instance, field='platform_instance')
    return payload


def _resolve_datahub_emitter(
    *,
    emitter: Optional[Any],
    emitter_factory: Optional[Any],
    datahub_module: Optional[Any],
    emitter_kwargs: Mapping[str, Any],
) -> Any:
    if emitter is not None:
        return emitter
    if emitter_factory is not None:
        return emitter_factory()
    module = require_optional(DATAHUB, feature='datahub', label='datahub', module=datahub_module)

    candidates: Tuple[Any, ...] = (
        getattr(getattr(getattr(module, 'emitter', None), 'rest_emitter', None), 'DatahubRestEmitter', None),
        getattr(getattr(module, 'emitter', None), 'DatahubRestEmitter', None),
        getattr(module, 'DatahubRestEmitter', None),
    )
    for candidate in candidates:
        if callable(candidate):
            return candidate(**dict(emitter_kwargs))
    raise AttributeError('DatahubRestEmitter not found')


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
    **emitter_kwargs: Any,
) -> Mapping[str, Any]:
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
    if not callable(emit):
        raise AttributeError('DataHub emitter emit method not found')
    emit(payload)
    return payload
