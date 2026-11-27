"""OpenLineage adapter helpers.

Responsibility: Adapt openLineage adapter helpers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt
from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_core.runtime.sdk.boundary import call_sdk
from di_effect_core.runtime.sdk.boundary import import_sdk
from di_effect_core.runtime.sdk.boundary import optional_sdk_attr
from di_effect_core.runtime.sdk.boundary import sdk_module_name
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.runtime.integrations.dependencies import require_governance_dependency
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OPENLINEAGE

# ============================================================================
# Public API
# ============================================================================


def openlineage_dataset(
    asset: object,
    *,
    namespace: str | None = None,
    name: str | None = None,
    facets: Mapping[str, object] | None = None,
) -> Mapping[str, object]:
    """Build a minimal OpenLineage dataset payload."""
    dataset_name = normalize_non_empty_str(name or _normalize_asset_name(asset), field="name")
    resolved_namespace = normalize_non_empty_str(namespace or "default", field="namespace")
    payload: dict[str, object] = {
        "namespace": resolved_namespace,
        "name": dataset_name,
    }
    if facets:
        payload["facets"] = dict(facets)
    return payload


def openlineage_run_event(  # noqa: PLR0913
    event_type: str,
    *,
    run_id: str,
    job_name: str,
    inputs: Sequence[object] = (),
    outputs: Sequence[object] = (),
    job_namespace: str = "di-effect",
    dataset_namespace: str = "default",
    producer: str = "di-effect",
    event_time: str | None = None,
    run_facets: Mapping[str, object] | None = None,
    job_facets: Mapping[str, object] | None = None,
    ir_envelope: Mapping[str, object] | None = None,
) -> Mapping[str, object]:
    """Build a minimal OpenLineage run event payload."""
    normalized_type = normalize_non_empty_str(event_type, field="event_type")
    run_identifier = normalize_non_empty_str(run_id, field="run_id")
    job_label = normalize_non_empty_str(job_name, field="job_name")
    job_ns = normalize_non_empty_str(job_namespace, field="job_namespace")
    dataset_ns = normalize_non_empty_str(dataset_namespace, field="dataset_namespace")
    event_timestamp = event_time or _utc_iso()

    merged_run_facets = dict(run_facets or {})
    if ir_envelope is not None and "ir" not in merged_run_facets:
        merged_run_facets["ir"] = dict(ir_envelope)

    run_payload: dict[str, object] = {"runId": run_identifier}
    job_payload: dict[str, object] = {"namespace": job_ns, "name": job_label}
    payload: dict[str, object] = {
        "eventType": normalized_type,
        "eventTime": event_timestamp,
        "producer": producer,
        "run": run_payload,
        "job": job_payload,
        "inputs": [openlineage_dataset(asset, namespace=dataset_ns) for asset in inputs],
        "outputs": [openlineage_dataset(asset, namespace=dataset_ns) for asset in outputs],
    }
    if merged_run_facets:
        run_payload["facets"] = merged_run_facets
    if job_facets:
        job_payload["facets"] = {str(key): value for key, value in job_facets.items()}
    return payload


def emit_openlineage_event(
    event: Mapping[str, object],
    *,
    client: object | None = None,
    openlineage_module: object | None = None,
) -> Mapping[str, object]:
    """Emit a run event payload through the OpenLineage client.

    The client accepts only the event classes of its SDK, so the payload is rebuilt as the
    SDK's run event before it is emitted. The SDK enforces the OpenLineage rules that the
    payload builder leaves open: a UUID run id and a known event type.
    """
    module = require_governance_dependency(
        INTEGRATION_OPENLINEAGE,
        feature="openlineage",
        label="openlineage",
        module=openlineage_module,
    )
    active_client = client if client is not None else _new_openlineage_client(module)
    emit = getattr(active_client, "emit", None)
    emit = require_callable(emit, message="OpenLineage client emit method not callable")
    call_sdk(emit, _sdk_run_event(event, module))
    return event


# ============================================================================
# Private Helpers
# ============================================================================


def _utc_iso() -> str:
    return dt.datetime.now(dt.UTC).isoformat()


def _normalize_asset_name(asset: object) -> str:
    """Normalize asset name."""
    if isinstance(asset, DataAssetRef):
        return normalize_non_empty_str(asset.name, field="asset")
    return normalize_non_empty_str(str(asset), field="asset")


def _new_openlineage_client(module: object) -> object:
    """Build the SDK's client from the first factory the SDK layout offers."""
    for candidate in _openlineage_client_factories(module):
        if callable(candidate):
            return call_sdk(candidate)
    raise AttributeError("OpenLineageClient not found")


def _sdk_run_event(event: Mapping[str, object], module: object) -> object:
    """Rebuild a run event payload as the SDK's run event."""
    events = _openlineage_events(module)
    run = _section(event, "run")
    job = _section(event, "job")
    return call_sdk(
        events.RunEvent,
        eventTime=event["eventTime"],
        producer=event["producer"],
        eventType=call_sdk(events.RunState, event["eventType"]),
        run=call_sdk(events.Run, runId=run["runId"], facets=_facets(run)),
        job=call_sdk(events.Job, namespace=job["namespace"], name=job["name"], facets=_facets(job)),
        inputs=[_sdk_dataset(events.InputDataset, item) for item in _sections(event, "inputs")],
        outputs=[_sdk_dataset(events.OutputDataset, item) for item in _sections(event, "outputs")],
    )


def _sdk_dataset(dataset_type: object, dataset: Mapping[str, object]) -> object:
    """Rebuild one dataset payload as the SDK's input or output dataset."""
    return call_sdk(
        dataset_type,
        namespace=dataset["namespace"],
        name=dataset["name"],
        facets=_facets(dataset),
    )


def _section(payload: Mapping[str, object], key: str) -> Mapping[str, object]:
    """Return one mapping-valued field of an event payload."""
    value = payload[key]
    if not isinstance(value, Mapping):
        raise TypeError(f"OpenLineage event field {key!r} must be a mapping")
    return value


def _sections(payload: Mapping[str, object], key: str) -> list[Mapping[str, object]]:
    """Return one list-valued field of an event payload, every item a mapping."""
    value = payload.get(key, ())
    if not isinstance(value, Sequence) or isinstance(value, str | bytes):
        raise TypeError(f"OpenLineage event field {key!r} must be a sequence of mappings")
    items: list[Mapping[str, object]] = []
    for item in value:
        if not isinstance(item, Mapping):
            raise TypeError(f"OpenLineage event field {key!r} must be a sequence of mappings")
        items.append(item)
    return items


def _facets(payload: Mapping[str, object]) -> dict[str, object]:
    """Return the facets of a run, job or dataset payload; none is an empty mapping."""
    facets = payload.get("facets", {})
    if not isinstance(facets, Mapping):
        raise TypeError("OpenLineage facets must be a mapping")
    return {str(key): value for key, value in facets.items()}


def _openlineage_events(module: object) -> DynamicValue:
    """Return the SDK module that defines the event classes, from the real SDK layout."""
    for holder in (module, optional_sdk_attr(module, "client")):
        events = optional_sdk_attr(holder, "event_v2")
        if events is not None:
            return events
    module_name = sdk_module_name(module)
    try:
        return import_sdk(f"{module_name}.event_v2", label="openlineage")
    except ImportError:
        return import_sdk(f"{module_name}.client.event_v2", label="openlineage")


def _openlineage_client_factories(module: object) -> tuple[object, ...]:
    """Return candidate OpenLineage client factories from the real SDK layout."""
    module_name = sdk_module_name(module)
    imported_client_module = None
    imported_client_client_module = None
    if module_name:
        try:
            imported_client_module = import_sdk(f"{module_name}.client", label="openlineage")
        except ImportError:
            imported_client_module = None
        try:
            imported_client_client_module = import_sdk(
                f"{module_name}.client.client",
                label="openlineage",
            )
        except ImportError:
            imported_client_client_module = None

    return (
        optional_sdk_attr(module, "OpenLineageClient"),
        optional_sdk_attr(optional_sdk_attr(module, "client"), "OpenLineageClient"),
        optional_sdk_attr(imported_client_module, "OpenLineageClient"),
        optional_sdk_attr(imported_client_client_module, "OpenLineageClient"),
    )
