"""OpenLineage adapter helpers.

Responsibility: Adapt openLineage adapter helpers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_core.optional.core import require_optional
from di_effect_governance.assets import DataAssetRef

# ============================================================================
# Dependency Guard
# ============================================================================

_OPENLINEAGE = optional('openlineage-client', import_path='openlineage')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_openlineage_event',
    'openlineage_dataset',
    'openlineage_run_event',
]

# ============================================================================
# Public API
# ============================================================================


def openlineage_dataset(
    asset: Any,
    *,
    namespace: Optional[str] = None,
    name: Optional[str] = None,
    facets: Optional[Mapping[str, Any]] = None,
) -> Mapping[str, Any]:
    """Build a minimal OpenLineage dataset payload.

    Args:
        asset (Any): Asset reference or object used to derive the dataset name.
        namespace (Optional[str]): Optional dataset namespace override.
        name (Optional[str]): Optional dataset name override.
        facets (Optional[Mapping[str, Any]]): Optional OpenLineage facets mapping.

    Returns:
        Mapping[str, Any]: Minimal OpenLineage dataset payload.
    """
    dataset_name = normalize_non_empty_str(name or _normalize_asset_name(asset), field='name')
    resolved_namespace = normalize_non_empty_str(namespace or 'default', field='namespace')
    payload: Dict[str, Any] = {
        'namespace': resolved_namespace,
        'name': dataset_name,
    }
    if facets:
        payload['facets'] = dict(facets)
    return payload


def openlineage_run_event(  # noqa: PLR0913
    event_type: str,
    *,
    run_id: str,
    job_name: str,
    inputs: Sequence[Any] = (),
    outputs: Sequence[Any] = (),
    job_namespace: str = 'di-effect',
    dataset_namespace: str = 'default',
    producer: str = 'di-effect',
    event_time: Optional[str] = None,
    run_facets: Optional[Mapping[str, Any]] = None,
    job_facets: Optional[Mapping[str, Any]] = None,
    ir_envelope: Optional[Mapping[str, Any]] = None,
) -> Mapping[str, Any]:
    """Build a minimal OpenLineage run event payload.

    Args:
        event_type (str): OpenLineage event type.
        run_id (str): Run identifier.
        job_name (str): Job name.
        inputs (Sequence[Any]): Input assets.
        outputs (Sequence[Any]): Output assets.
        job_namespace (str): Job namespace string.
        dataset_namespace (str): Dataset namespace string.
        producer (str): Producer identifier.
        event_time (Optional[str]): Optional event time override.
        run_facets (Optional[Mapping[str, Any]]): Optional run facets mapping.
        job_facets (Optional[Mapping[str, Any]]): Optional job facets mapping.
        ir_envelope (Optional[Mapping[str, Any]]): Optional IR envelope payload.

    Returns:
        Mapping[str, Any]: OpenLineage event payload.
    """
    normalized_type = normalize_non_empty_str(event_type, field='event_type')
    run_identifier = normalize_non_empty_str(run_id, field='run_id')
    job_label = normalize_non_empty_str(job_name, field='job_name')
    job_ns = normalize_non_empty_str(job_namespace, field='job_namespace')
    dataset_ns = normalize_non_empty_str(dataset_namespace, field='dataset_namespace')
    event_timestamp = event_time or _utc_iso()

    merged_run_facets = dict(run_facets or {})
    if ir_envelope is not None and 'ir' not in merged_run_facets:
        merged_run_facets['ir'] = dict(ir_envelope)

    payload: Dict[str, Any] = {
        'eventType': normalized_type,
        'eventTime': event_timestamp,
        'producer': producer,
        'run': {'runId': run_identifier},
        'job': {'namespace': job_ns, 'name': job_label},
        'inputs': [openlineage_dataset(asset, namespace=dataset_ns) for asset in inputs],
        'outputs': [openlineage_dataset(asset, namespace=dataset_ns) for asset in outputs],
    }
    if merged_run_facets:
        payload['run']['facets'] = merged_run_facets
    if job_facets:
        payload['job']['facets'] = dict(job_facets)
    return payload


def emit_openlineage_event(
    event: Mapping[str, Any],
    *,
    client: Optional[Any] = None,
    openlineage_module: Optional[Any] = None,
) -> Mapping[str, Any]:
    """Emit an OpenLineage event using the provided client.

    Args:
        event (Mapping[str, Any]): OpenLineage event payload to emit.
        client (Optional[Any]): Optional pre-built OpenLineage client.
        openlineage_module (Optional[Any]): Optional module override for testing.

    Returns:
        Mapping[str, Any]: Original event payload after emission.
    """
    active_client = _resolve_openlineage_client(
        client=client, openlineage_module=openlineage_module
    )
    emit = getattr(active_client, 'emit', None)
    emit = require_callable(emit, message='OpenLineage client emit method not callable')
    emit(event)
    return event


# ============================================================================
# Private Helpers
# ============================================================================


def _utc_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _normalize_asset_name(asset: Any) -> str:
    """Normalize asset name.

    Args:
        asset (Any): Asset reference or value to normalize.

    Returns:
        str: Normalized asset name.
    """
    if isinstance(asset, DataAssetRef):
        return normalize_non_empty_str(asset.name, field='asset')
    return normalize_non_empty_str(str(asset), field='asset')


def _resolve_openlineage_client(
    *,
    client: Optional[Any],
    openlineage_module: Optional[Any],
) -> Any:
    """Resolve openlineage client.

    Args:
        client (Optional[Any]): Optional pre-built OpenLineage client.
        openlineage_module (Optional[Any]): Optional module override for testing.

    Returns:
        Any: Active OpenLineage client instance.

    Raises:
        AttributeError: If an `OpenLineageClient` constructor cannot be located.
    """
    if client is not None:
        return client
    module = require_optional(
        _OPENLINEAGE,
        feature='openlineage',
        label='openlineage',
        module=openlineage_module,
    )

    candidates: Tuple[Any, ...] = (
        getattr(module, 'OpenLineageClient', None),
        getattr(getattr(module, 'client', None), 'OpenLineageClient', None),
    )
    for candidate in candidates:
        if callable(candidate):
            return candidate()
    raise AttributeError('OpenLineageClient not found')
