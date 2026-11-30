"""OpenLineage run events in the naming and facets of the OpenLineage specification.

Responsibility: build run events whose datasets name their physical namespace, with the job type,
schema, parent run and column lineage facets, and emit them through the OpenLineage client.
Usage: import when a pipeline or an example reports lineage to an OpenLineage receiver.
Boundary: no transport is configured here; the SDK's client reads its own configuration.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt
import importlib.metadata as _metadata
from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_core.runtime.sdk.boundary import call_sdk
from di_effect_core.runtime.sdk.boundary import import_sdk
from di_effect_core.runtime.sdk.boundary import optional_sdk_attr
from di_effect_core.runtime.sdk.boundary import sdk_module_name
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_governance.runtime.integrations.dependencies import require_governance_dependency
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OPENLINEAGE

# ============================================================================
# Types and Constants
# ============================================================================

PRODUCER = (
    f"https://pypi.org/project/di-effect-governance/{_metadata.version('di-effect-governance')}/"
)
JOB_INTEGRATION = "DI_EFFECT"
# The job types and processing types of the `jobType` facet that this module emits.
JOB_TYPES = ("PIPELINE", "STEP")
PROCESSING_TYPES = ("BATCH", "STREAMING")
_FILE_SCHEME = "file"

# ============================================================================
# Public API
# ============================================================================


def openlineage_namespace(scheme: str, authority: str | None = None) -> str:
    """Return a dataset namespace in the naming form of OpenLineage, as `postgres://host:5432`."""
    kind = normalize_non_empty_str(scheme, field="scheme").lower()
    if kind == _FILE_SCHEME and authority is None:
        return _FILE_SCHEME
    where = normalize_non_empty_str(authority or "", field="authority")
    return f"{kind}://{where}"


def openlineage_dataset(
    namespace: str,
    name: str,
    *,
    fields: Sequence[Mapping[str, object]] | None = None,
    column_lineage: Mapping[str, Sequence[tuple[str, str, str]]] | None = None,
    facets: Mapping[str, object] | None = None,
) -> Mapping[str, object]:
    """Build an OpenLineage dataset in its physical namespace.

    `fields` (`{"name", "type"}` each) become the `schema` facet; `column_lineage` maps an output
    field to the `(namespace, name, field)` of each input field it comes from.
    """
    dataset_name = normalize_non_empty_str(name, field="name")
    if not isinstance(namespace, str) or not namespace.strip():
        raise ValueError(f"OpenLineage dataset {dataset_name!r} has no namespace")
    merged: dict[str, object] = dict(facets or {})
    if fields:
        merged["schema"] = {"fields": [_schema_field(dataset_name, field) for field in fields]}
    if column_lineage:
        merged["columnLineage"] = {
            "fields": {
                str(output): {
                    "inputFields": [
                        {"namespace": ns, "name": source, "field": field}
                        for ns, source, field in inputs
                    ]
                }
                for output, inputs in column_lineage.items()
            }
        }
    payload: dict[str, object] = {"namespace": namespace.strip(), "name": dataset_name}
    if merged:
        payload["facets"] = merged
    return payload


def openlineage_run_event(  # noqa: PLR0913
    event_type: str,
    *,
    run_id: str,
    job_name: str,
    inputs: Sequence[Mapping[str, object]] = (),
    outputs: Sequence[Mapping[str, object]] = (),
    job_namespace: str = "di-effect",
    job_type: str = "STEP",
    processing_type: str = "BATCH",
    parent_run_id: str | None = None,
    parent_job_namespace: str | None = None,
    parent_job_name: str | None = None,
    producer: str = PRODUCER,
    event_time: str | None = None,
    run_facets: Mapping[str, object] | None = None,
    job_facets: Mapping[str, object] | None = None,
    ir_envelope: Mapping[str, object] | None = None,
) -> Mapping[str, object]:
    """Build an OpenLineage run event over datasets built by `openlineage_dataset`."""
    merged_run_facets = dict(run_facets or {})
    if ir_envelope is not None and "ir" not in merged_run_facets:
        merged_run_facets["ir"] = dict(ir_envelope)
    if parent_run_id is not None:
        merged_run_facets["parent"] = {
            "run": {"runId": normalize_non_empty_str(parent_run_id, field="parent_run_id")},
            "job": {
                "namespace": normalize_non_empty_str(
                    parent_job_namespace or "", field="parent_job_namespace"
                ),
                "name": normalize_non_empty_str(parent_job_name or "", field="parent_job_name"),
            },
        }
    merged_job_facets = {str(key): value for key, value in (job_facets or {}).items()}
    merged_job_facets.setdefault(
        "jobType",
        {
            "processingType": _one_of(processing_type, PROCESSING_TYPES, field="processing_type"),
            "integration": JOB_INTEGRATION,
            "jobType": _one_of(job_type, JOB_TYPES, field="job_type"),
        },
    )
    run_payload: dict[str, object] = {"runId": normalize_non_empty_str(run_id, field="run_id")}
    if merged_run_facets:
        run_payload["facets"] = merged_run_facets
    return {
        "eventType": normalize_non_empty_str(event_type, field="event_type"),
        "eventTime": event_time or _utc_iso(),
        "producer": normalize_non_empty_str(producer, field="producer"),
        "run": run_payload,
        "job": {
            "namespace": normalize_non_empty_str(job_namespace, field="job_namespace"),
            "name": normalize_non_empty_str(job_name, field="job_name"),
            "facets": merged_job_facets,
        },
        "inputs": [_checked_dataset(item) for item in inputs],
        "outputs": [_checked_dataset(item) for item in outputs],
    }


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
    """Return the current UTC time with the `Z` designator; OpenMetadata 2.1.1 refuses `+00:00`."""
    return dt.datetime.now(dt.UTC).isoformat().replace("+00:00", "Z")


def _schema_field(dataset: str, field: Mapping[str, object]) -> dict[str, str]:
    """Return one field of the `schema` facet; a field without a type is sent without one."""
    name = field.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"OpenLineage dataset {dataset!r} has a field without a name")
    kind = field.get("type")
    return {"name": name.strip()} if kind is None else {"name": name.strip(), "type": str(kind)}


def _one_of(value: str, allowed: Sequence[str], *, field: str) -> str:
    """Return a value of a closed set, refusing any other with the set it names."""
    if value not in allowed:
        raise ValueError(f"{field} must be one of {', '.join(allowed)}; got {value!r}")
    return value


def _checked_dataset(dataset: Mapping[str, object]) -> dict[str, object]:
    """Return a dataset of an event; a dataset without a namespace is refused by its name."""
    if not isinstance(dataset, Mapping):
        raise TypeError("an OpenLineage event takes datasets built by openlineage_dataset")
    name = dataset.get("name")
    namespace = dataset.get("namespace")
    if not isinstance(namespace, str) or not namespace.strip():
        raise ValueError(f"OpenLineage dataset {name!r} has no namespace")
    return dict(dataset)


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
        run=call_sdk(events.Run, runId=run["runId"], facets=_sdk_facets(run, module)),
        job=call_sdk(
            events.Job,
            namespace=job["namespace"],
            name=job["name"],
            facets=_sdk_facets(job, module),
        ),
        inputs=[
            _sdk_dataset(events.InputDataset, item, module) for item in _sections(event, "inputs")
        ],
        outputs=[
            _sdk_dataset(events.OutputDataset, item, module) for item in _sections(event, "outputs")
        ],
    )


def _sdk_dataset(dataset_type: object, dataset: Mapping[str, object], module: object) -> object:
    """Rebuild one dataset payload as the SDK's input or output dataset."""
    return call_sdk(
        dataset_type,
        namespace=dataset["namespace"],
        name=dataset["name"],
        facets=_sdk_facets(dataset, module),
    )


def _sdk_facets(payload: Mapping[str, object], module: object) -> dict[str, object]:
    """Return a payload's facets, the ones this module builds rebuilt as the SDK's facet classes."""
    facets = _facets(payload)
    for key, build in _SDK_FACET_BUILDERS.items():
        value = facets.get(key)
        if isinstance(value, Mapping):
            facets[key] = build(value, module)
    return facets


def _job_type_facet(value: Mapping[str, object], module: object) -> object:
    facet = _facet_module(module, "job_type_job")
    return call_sdk(
        facet.JobTypeJobFacet,
        processingType=value["processingType"],
        integration=value["integration"],
        jobType=value.get("jobType"),
    )


def _parent_facet(value: Mapping[str, object], module: object) -> object:
    facet = _facet_module(module, "parent_run")
    run = _section(value, "run")
    job = _section(value, "job")
    return call_sdk(
        facet.ParentRunFacet,
        run=call_sdk(facet.Run, runId=run["runId"]),
        job=call_sdk(facet.Job, namespace=job["namespace"], name=job["name"]),
    )


def _schema_facet(value: Mapping[str, object], module: object) -> object:
    facet = _facet_module(module, "schema_dataset")
    fields = [
        call_sdk(facet.SchemaDatasetFacetFields, name=field["name"], type=field.get("type"))
        for field in _sections(value, "fields")
    ]
    return call_sdk(facet.SchemaDatasetFacet, fields=fields)


def _column_lineage_facet(value: Mapping[str, object], module: object) -> object:
    facet = _facet_module(module, "column_lineage_dataset")
    fields = {
        str(output): call_sdk(
            facet.Fields,
            inputFields=[
                call_sdk(
                    facet.InputField,
                    namespace=source["namespace"],
                    name=source["name"],
                    field=source["field"],
                )
                for source in _sections(_field_lineage(output, sources), "inputFields")
            ],
        )
        for output, sources in _section(value, "fields").items()
    }
    return call_sdk(facet.ColumnLineageDatasetFacet, fields=fields)


def _field_lineage(output: object, sources: object) -> Mapping[str, object]:
    """Return the lineage of one output field, which must be a mapping."""
    if not isinstance(sources, Mapping):
        raise TypeError(f"OpenLineage column lineage of field {output!r} must be a mapping")
    return sources


_SDK_FACET_BUILDERS = {
    "jobType": _job_type_facet,
    "parent": _parent_facet,
    "schema": _schema_facet,
    "columnLineage": _column_lineage_facet,
}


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


def _facet_module(module: object, name: str) -> DynamicValue:
    """Return one facet module of the SDK's `facet_v2` package, from the real SDK layout."""
    for holder in (module, optional_sdk_attr(module, "client")):
        found = optional_sdk_attr(optional_sdk_attr(holder, "facet_v2"), name)
        if found is not None:
            return found
    return import_sdk(f"{sdk_module_name(module)}.client.facet_v2.{name}", label="openlineage")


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
