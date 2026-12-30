"""Data map snapshot helpers.

Responsibility: Build and compare data map snapshots for pipeline metadata.
Usage: Use to capture dataset mappings and snapshots.
Boundary: Does not crawl external catalogs.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_core.graph.kernel.graph import GraphKernel
from di_effect_core.graph.lineage import LineageEdge
from di_effect_core.graph.lineage import build_lineage_kernel
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_data.ir.query.logical import build_query_logical_ir
from di_effect_data.ir.storage.cas import cas_hash
from di_effect_data.ir.translation.pipeline import build_pipeline_ir
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_stdlib.runtime.time import utc_now

# ============================================================================
# Public API
# ============================================================================


def build_data_map_snapshot(  # noqa: C901
    specs: Sequence[PipelineSpec],
    *,
    snapshot_time: str | None = None,
    release_version: str | None = None,
    dataset_overrides: Mapping[str, Mapping[str, object]] | None = None,
) -> dict[str, object]:
    """Build a data map snapshot for pipeline specs."""
    specs = (specs,) if isinstance(specs, PipelineSpec) else tuple(specs)
    if not specs:
        raise ValueError("specs must be non-empty")
    specs = tuple(sorted(specs, key=lambda spec: spec.name))
    if snapshot_time is None:
        snapshot_time = utc_now(suffix="")
    if release_version is None:
        release_version = _normalize_release_version(specs)

    lineage = []
    dataset_ids = set()
    producers: dict[str, PipelineSpec] = {}
    consumers: dict[str, PipelineSpec] = {}
    for spec in specs:
        for step in spec.ordered_steps():
            dataset_ids.update(step.inputs)
            dataset_ids.update(step.outputs)
            for dataset_id in step.outputs:
                producers.setdefault(dataset_id, spec)
            for dataset_id in step.inputs:
                consumers.setdefault(dataset_id, spec)
        lineage.extend(_collect_lineage_edges(spec, release_version=release_version))
    lineage = _sorted_lineage_entries(lineage)

    overrides = dataset_overrides or {}
    datasets: list[dict[str, object]] = []
    for dataset_id in sorted(dataset_ids):
        override = mapping_payload(overrides.get(dataset_id, {}))
        spec = producers.get(dataset_id) or consumers.get(dataset_id)
        pipeline_meta = mapping_payload(spec.metadata or {}) if spec is not None else {}
        owner = (
            override.get("owner")
            or pipeline_meta.get("catalog.owner")
            or pipeline_meta.get("ownership.team")
        )
        tier = override.get("tier") or pipeline_meta.get("catalog.tier")
        classification = override.get("classification") or pipeline_meta.get(
            "governance.classification"
        )
        region = (
            override.get("region")
            or override.get("governance.region")
            or pipeline_meta.get("governance.region")
        )
        schema = mapping_payload(override.get("schema"))
        if not schema and spec is not None:
            schema = mapping_payload(_dataset_schema_from_steps(dataset_id, spec.ordered_steps()))
        if not schema:
            schema = {"name": "unknown", "version": "unknown"}
        schema_map = cast("Mapping[str, object]", schema)
        dataset_entry: dict[str, object] = {
            "id": dataset_id,
            "owner": str(owner or "unknown"),
            "tier": str(tier or "unknown"),
            "schema": {
                "name": str(schema_map.get("name", "unknown")),
                "version": str(schema_map.get("version", "unknown")),
            },
            "inputs": [],
            "outputs": [],
        }
        if classification is not None:
            dataset_entry["classification"] = str(classification)
        if region is not None:
            dataset_entry["region"] = str(region)
        datasets.append(dataset_entry)

    lineage_kernel = _lineage_kernel_from_entries(
        dataset_ids=(str(dataset["id"]) for dataset in datasets),
        lineage=lineage,
    )

    for dataset in datasets:
        dataset_id = str(dataset["id"])
        dataset["inputs"] = list(
            lineage_kernel.neighbors(
                dataset_id,
                relation_types=("lineage",),
                direction="incoming",
            )
        )
        dataset["outputs"] = list(
            lineage_kernel.neighbors(
                dataset_id,
                relation_types=("lineage",),
                direction="outgoing",
            )
        )

    payload: dict[str, object] = {
        "snapshot_time": snapshot_time,
        "datasets": datasets,
        "lineage": lineage,
    }
    if release_version:
        payload["release_version"] = release_version
    return payload


def index_data_map_snapshot(snapshot: Mapping[str, object]) -> dict[str, Mapping[str, object]]:
    """Build a simple `id -> dataset` index from a snapshot."""
    index: dict[str, Mapping[str, object]] = {}
    for item in mapping_list(snapshot.get("datasets")):
        dataset_id = item.get("id")
        if dataset_id:
            index[str(dataset_id)] = cast("Mapping[str, object]", item)
    return index


def filter_data_map_snapshot(
    snapshot: Mapping[str, object],
    *,
    owner: str | None = None,
    tier: str | None = None,
    region: str | None = None,
    classification: str | None = None,
    text: str | None = None,
) -> tuple[Mapping[str, object], ...]:
    """Filter datasets in a snapshot by common governance fields."""
    owner_value = owner.strip().lower() if owner else None
    tier_value = tier.strip().lower() if tier else None
    region_value = region.strip().lower() if region else None
    classification_value = classification.strip().lower() if classification else None
    query = text.strip().lower() if text else None

    results = []
    for item in mapping_list(snapshot.get("datasets")):
        item_map = mapping_payload(item)
        if owner_value and str(item_map.get("owner", "")).lower() != owner_value:
            continue
        if tier_value and str(item_map.get("tier", "")).lower() != tier_value:
            continue
        if region_value:
            item_region = item_map.get("region")
            if item_region is None:
                item_region = item_map.get("governance.region")
            if str(item_region or "").lower() != region_value:
                continue
        if (
            classification_value
            and str(item_map.get("classification", "")).lower() != classification_value
        ):
            continue
        if query:
            haystack = " ".join(
                (
                    str(item_map.get("id", "")),
                    str(item_map.get("owner", "")),
                    str(item_map.get("tier", "")),
                    str(item_map.get("region") or item_map.get("governance.region") or ""),
                    str(item_map.get("classification", "")),
                )
            ).lower()
            if query not in haystack:
                continue
        results.append(item_map)
    return tuple(results)


def diff_data_map_snapshots(
    previous: Mapping[str, object],
    current: Mapping[str, object],
) -> Mapping[str, object]:
    """Compute a minimal diff between two data map snapshots."""
    prev_index = index_data_map_snapshot(previous)
    curr_index = index_data_map_snapshot(current)
    prev_ids = set(prev_index)
    curr_ids = set(curr_index)

    added_datasets = sorted(curr_ids - prev_ids)
    removed_datasets = sorted(prev_ids - curr_ids)

    schema_changes = []
    owner_changes = []
    tier_changes = []
    classification_changes = []

    for dataset_id in sorted(prev_ids & curr_ids):
        prev_ds = prev_index[dataset_id]
        curr_ds = curr_index[dataset_id]
        if prev_ds.get("schema") != curr_ds.get("schema"):
            schema_changes.append(
                {
                    "id": dataset_id,
                    "before": prev_ds.get("schema"),
                    "after": curr_ds.get("schema"),
                }
            )
        if prev_ds.get("owner") != curr_ds.get("owner"):
            owner_changes.append(
                {
                    "id": dataset_id,
                    "before": prev_ds.get("owner"),
                    "after": curr_ds.get("owner"),
                }
            )
        if prev_ds.get("tier") != curr_ds.get("tier"):
            tier_changes.append(
                {
                    "id": dataset_id,
                    "before": prev_ds.get("tier"),
                    "after": curr_ds.get("tier"),
                }
            )
        if prev_ds.get("classification") != curr_ds.get("classification"):
            classification_changes.append(
                {
                    "id": dataset_id,
                    "before": prev_ds.get("classification"),
                    "after": curr_ds.get("classification"),
                }
            )

    prev_edges = _edge_set(previous)
    curr_edges = _edge_set(current)
    added_edges = sorted(curr_edges - prev_edges)
    removed_edges = sorted(prev_edges - curr_edges)

    return {
        "datasets.added": added_datasets,
        "datasets.removed": removed_datasets,
        "schema.changed": schema_changes,
        "owner.changed": owner_changes,
        "tier.changed": tier_changes,
        "classification.changed": classification_changes,
        "lineage.added": [{"from": src, "to": dst} for src, dst in added_edges],
        "lineage.removed": [{"from": src, "to": dst} for src, dst in removed_edges],
    }


def compute_data_map_impact(snapshot: Mapping[str, object], dataset_id: str) -> tuple[str, ...]:
    """Compute transitive downstream impact for a dataset."""
    dataset_id = str(dataset_id)
    return _lineage_kernel_from_snapshot(snapshot).reachable((dataset_id,))


def compute_data_map_upstream(snapshot: Mapping[str, object], dataset_id: str) -> tuple[str, ...]:
    """Compute transitive upstream dependencies for a dataset."""
    dataset_id = str(dataset_id)
    return _lineage_kernel_from_snapshot(snapshot).reachable((dataset_id,), direction="incoming")


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_release_version(specs: Sequence[PipelineSpec]) -> str | None:
    """Normalize release version."""
    versions = {spec.metadata.get("release.version") for spec in specs if spec.metadata}
    versions.discard(None)
    if len(versions) == 1:
        return str(versions.pop())
    return None


def _collect_lineage_edges(
    spec: PipelineSpec,
    *,
    release_version: str | None,
) -> tuple[dict[str, object], ...]:
    """Collect lineage edges for a pipeline spec."""
    edges: list[dict[str, object]] = []
    pipeline_hash = cas_hash(build_pipeline_ir(spec))
    query_payload = build_query_logical_ir(spec)
    logical_hash = cas_hash(query_payload) if query_payload else None
    for step in spec.ordered_steps():
        if not step.inputs or not step.outputs:
            continue
        for input_ds in step.inputs:
            for output_ds in step.outputs:
                entry: dict[str, object] = {
                    "from": input_ds,
                    "to": output_ds,
                    "pipeline": spec.name,
                    "step": step.name,
                }
                if release_version:
                    entry["release_version"] = release_version
                entry["pipeline_ir_hash"] = pipeline_hash
                if logical_hash:
                    entry["query_ir_logical_hash"] = logical_hash
                edges.append(entry)
    return tuple(edges)


def _lineage_kernel_from_entries(
    *,
    dataset_ids: Iterable[str],
    lineage: Iterable[Mapping[str, object]],
) -> GraphKernel:
    """Build one lineage graph kernel from snapshot lineage payloads."""
    normalized_ids = {
        str(dataset_id).strip() for dataset_id in dataset_ids if str(dataset_id).strip()
    }
    edge_pairs = set()
    for edge in lineage:
        source = str(edge.get("from") or "").strip()
        target = str(edge.get("to") or "").strip()
        if not source or not target:
            continue
        normalized_ids.add(source)
        normalized_ids.add(target)
        edge_pairs.add((source, target))
    return build_lineage_kernel(
        (LineageEdge(upstream=source, downstream=target) for source, target in sorted(edge_pairs)),
        asset_ids=tuple(sorted(normalized_ids)),
    )


def _lineage_kernel_from_snapshot(snapshot: Mapping[str, object]) -> GraphKernel:
    """Build one lineage graph kernel from a snapshot payload."""
    edge_pairs = _edge_set(snapshot)
    return build_lineage_kernel(
        (LineageEdge(upstream=source, downstream=target) for source, target in sorted(edge_pairs)),
        asset_ids=tuple(sorted(index_data_map_snapshot(snapshot))),
    )


def _edge_set(snapshot: Mapping[str, object]) -> set:
    """Return lineage edge pairs for a snapshot."""
    pairs = set()
    for edge in mapping_list(snapshot.get("lineage")):
        source = edge.get("from")
        target = edge.get("to")
        if source is None or target is None:
            continue
        pairs.add((str(source), str(target)))
    return pairs


def _sorted_lineage_entries(entries: Iterable[Mapping[str, object]]) -> list[dict[str, object]]:
    """Return lineage entries in deterministic order."""
    normalized = [mapping_payload(entry) for entry in entries]
    normalized.sort(
        key=lambda item: (
            str(item.get("from") or ""),
            str(item.get("to") or ""),
            str(item.get("pipeline") or ""),
            str(item.get("step") or ""),
            str(item.get("release_version") or ""),
        )
    )
    return normalized


def _dataset_schema_from_steps(dataset_id: str, steps: Iterable[StepSpec]) -> dict[str, str] | None:
    """Return dataset schema from steps."""
    for step in steps:
        if dataset_id not in step.outputs:
            continue
        schema_name = step.metadata.get("schema.name") if step.metadata else None
        schema_version = step.metadata.get("schema.version") if step.metadata else None
        if schema_name or schema_version:
            return {
                "name": str(schema_name or "unknown"),
                "version": str(schema_version or "unknown"),
            }
    return None
