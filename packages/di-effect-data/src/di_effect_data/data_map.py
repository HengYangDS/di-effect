"""Data map snapshot helpers.

Responsibility: Build and compare data map snapshots for pipeline metadata.
Usage: Use to capture dataset mappings and snapshots.
Boundary: Does not crawl external catalogs.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.lineage import LineageEdge
from di_effect_core.graph.lineage import build_lineage_kernel
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_data_map_snapshot',
    'filter_data_map_snapshot',
    'index_data_map_snapshot',
]

# ============================================================================
# Public API
# ============================================================================


def build_data_map_snapshot(  # noqa: C901 - explicit snapshot assembly
    specs: Sequence[PipelineSpec],
    *,
    snapshot_time: Optional[str] = None,
    release_version: Optional[str] = None,
    dataset_overrides: Optional[Mapping[str, Mapping[str, object]]] = None,
) -> Dict[str, object]:
    """Build a data map snapshot for pipeline specs.

    Args:
        specs (Sequence[PipelineSpec]): Pipeline specs to include in the snapshot.
        snapshot_time (Optional[str]): Snapshot timestamp override (ISO-8601).
        release_version (Optional[str]): Release version to include in the payload.
        dataset_overrides (Optional[Mapping[str, Mapping[str, object]]]): Per-dataset metadata overrides.

    Returns:
        Dict[str, object]: Snapshot payload with datasets and lineage edges.

    Raises:
        ValueError: When specs is empty.
    """
    if isinstance(specs, PipelineSpec):
        specs = (specs,)
    if not specs:
        raise ValueError('specs must be non-empty')
    if snapshot_time is None:
        snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    if release_version is None:
        release_version = _normalize_release_version(specs)

    lineage = []
    dataset_ids = set()
    producers: Dict[str, PipelineSpec] = {}
    for spec in specs:
        for step in spec.steps:
            dataset_ids.update(step.inputs)
            dataset_ids.update(step.outputs)
            for dataset_id in step.outputs:
                producers.setdefault(dataset_id, spec)
        lineage.extend(_collect_lineage_edges(spec, release_version=release_version))

    overrides = dataset_overrides or {}
    datasets: List[Dict[str, object]] = []
    for dataset_id in sorted(dataset_ids):
        override = overrides.get(dataset_id, {})
        spec = producers.get(dataset_id) or specs[0]
        pipeline_meta = spec.metadata or {}
        owner = (
            override.get('owner')
            or pipeline_meta.get('catalog.owner')
            or pipeline_meta.get('ownership.team')
        )
        tier = override.get('tier') or pipeline_meta.get('catalog.tier')
        classification = override.get('classification') or pipeline_meta.get(
            'governance.classification'
        )
        region = (
            override.get('region')
            or override.get('governance.region')
            or pipeline_meta.get('governance.region')
        )
        schema = override.get('schema')
        if not isinstance(schema, Mapping):
            schema = _dataset_schema_from_steps(dataset_id, spec.steps)
        if not isinstance(schema, Mapping):
            schema = {'name': 'unknown', 'version': 'unknown'}
        schema_map = cast(Mapping[str, object], schema)
        dataset_entry: Dict[str, object] = {
            'id': dataset_id,
            'owner': str(owner or 'unknown'),
            'tier': str(tier or 'unknown'),
            'schema': {
                'name': str(schema_map.get('name', 'unknown')),
                'version': str(schema_map.get('version', 'unknown')),
            },
            'inputs': [],
            'outputs': [],
        }
        if classification is not None:
            dataset_entry['classification'] = str(classification)
        if region is not None:
            dataset_entry['region'] = str(region)
        datasets.append(dataset_entry)

    lineage_kernel = _lineage_kernel(
        dataset_ids=(str(dataset['id']) for dataset in datasets),
        lineage=lineage,
    )

    for dataset in datasets:
        dataset_id = str(dataset['id'])
        dataset['inputs'] = list(
            lineage_kernel.neighbors(
                dataset_id,
                relation_types=('lineage',),
                direction='incoming',
            )
        )
        dataset['outputs'] = list(
            lineage_kernel.neighbors(
                dataset_id,
                relation_types=('lineage',),
                direction='outgoing',
            )
        )

    payload: Dict[str, object] = {
        'snapshot_time': snapshot_time,
        'datasets': datasets,
        'lineage': lineage,
    }
    if release_version:
        payload['release_version'] = release_version
    return payload


def index_data_map_snapshot(snapshot: Mapping[str, object]) -> Dict[str, Mapping[str, object]]:
    """Build a simple `id -> dataset` index from a snapshot.

    Args:
        snapshot (Mapping[str, object]): Snapshot payload containing datasets.

    Returns:
        Dict[str, Mapping[str, object]]: Dataset index keyed by dataset id.
    """
    datasets = snapshot.get('datasets')
    if not isinstance(datasets, Iterable):
        return {}
    index: Dict[str, Mapping[str, object]] = {}
    for item in datasets:
        if not isinstance(item, Mapping):
            continue
        item_map = cast(Dict[str, Any], item)
        dataset_id = item_map.get('id')
        if dataset_id:
            index[str(dataset_id)] = cast(Mapping[str, object], item)
    return index


def filter_data_map_snapshot(  # noqa: C901 - explicit snapshot filtering
    snapshot: Mapping[str, object],
    *,
    owner: Optional[str] = None,
    tier: Optional[str] = None,
    region: Optional[str] = None,
    classification: Optional[str] = None,
    text: Optional[str] = None,
) -> Tuple[Mapping[str, object], ...]:
    """Filter datasets in a snapshot by common governance fields.

    Args:
        snapshot (Mapping[str, object]): Snapshot payload containing datasets.
        owner (Optional[str]): Optional owner filter.
        tier (Optional[str]): Optional tier filter.
        region (Optional[str]): Optional region filter.
        classification (Optional[str]): Optional classification filter.
        text (Optional[str]): Optional free-text filter.

    Returns:
        Tuple[Mapping[str, object], ...]: Filtered dataset entries.
    """
    datasets = snapshot.get('datasets')
    if not isinstance(datasets, Iterable):
        return ()
    owner_value = owner.strip().lower() if owner else None
    tier_value = tier.strip().lower() if tier else None
    region_value = region.strip().lower() if region else None
    classification_value = classification.strip().lower() if classification else None
    query = text.strip().lower() if text else None

    results = []
    for item in datasets:
        if not isinstance(item, Mapping):
            continue
        item_map = cast(Dict[str, Any], item)
        if owner_value and str(item_map.get('owner', '')).lower() != owner_value:
            continue
        if tier_value and str(item_map.get('tier', '')).lower() != tier_value:
            continue
        if region_value:
            item_region = item_map.get('region')
            if item_region is None:
                item_region = item_map.get('governance.region')
            if str(item_region or '').lower() != region_value:
                continue
        if (
            classification_value
            and str(item_map.get('classification', '')).lower() != classification_value
        ):
            continue
        if query:
            haystack = ' '.join(
                (
                    str(item_map.get('id', '')),
                    str(item_map.get('owner', '')),
                    str(item_map.get('tier', '')),
                    str(item_map.get('region') or item_map.get('governance.region') or ''),
                    str(item_map.get('classification', '')),
                )
            ).lower()
            if query not in haystack:
                continue
        results.append(item)
    return tuple(results)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_release_version(specs: Sequence[PipelineSpec]) -> Optional[str]:
    """Normalize release version.

    Args:
        specs (Sequence[PipelineSpec]): Pipeline specs that may carry release metadata.

    Returns:
        Optional[str]: Shared release version when all specs agree, otherwise `None`.
    """
    versions = {spec.metadata.get('release.version') for spec in specs if spec.metadata}
    versions.discard(None)
    if len(versions) == 1:
        return str(versions.pop())
    return None


def _collect_lineage_edges(
    spec: PipelineSpec,
    *,
    release_version: Optional[str],
) -> Tuple[Dict[str, object], ...]:
    """Collect lineage edges for a pipeline spec.

    Args:
        spec (PipelineSpec): Pipeline spec whose steps should be traversed.
        release_version (Optional[str]): Optional release version to embed in each edge.

    Returns:
        Tuple[Dict[str, object], ...]: Lineage edge payloads derived from the spec.
    """
    edges: List[Dict[str, object]] = []
    pipeline_hash = spec.metadata.get('pipeline.ir.hash') if spec.metadata else None
    for step in spec.steps:
        if not step.inputs or not step.outputs:
            continue
        logical_hash = step.metadata.get('query.ir.logical.hash') if step.metadata else None
        for input_ds in step.inputs:
            for output_ds in step.outputs:
                entry: Dict[str, object] = {
                    'from': input_ds,
                    'to': output_ds,
                    'pipeline': spec.name,
                    'step': step.name,
                }
                if release_version:
                    entry['release_version'] = release_version
                if pipeline_hash:
                    entry['pipeline_ir_hash'] = str(pipeline_hash)
                if logical_hash:
                    entry['query_ir_logical_hash'] = str(logical_hash)
                edges.append(entry)
    return tuple(edges)


def _lineage_kernel(
    *,
    dataset_ids: Iterable[str],
    lineage: Iterable[Mapping[str, object]],
) -> GraphKernel:
    """Build one lineage graph kernel from snapshot lineage payloads.

    Args:
        dataset_ids (Iterable[str]): Initial dataset identifiers.
        lineage (Iterable[Mapping[str, object]]): Set of lineage edge payloads.

    Returns:
        GraphKernel: The resulting lineage graph kernel.
    """
    normalized_ids = {
        str(dataset_id).strip() for dataset_id in dataset_ids if str(dataset_id).strip()
    }
    edge_pairs = set()
    for edge in lineage:
        source = str(edge.get('from') or '').strip()
        target = str(edge.get('to') or '').strip()
        if not source or not target:
            continue
        normalized_ids.add(source)
        normalized_ids.add(target)
        edge_pairs.add((source, target))
    return build_lineage_kernel(
        (LineageEdge(upstream=source, downstream=target) for source, target in sorted(edge_pairs)),
        asset_ids=tuple(sorted(normalized_ids)),
    )


def _dataset_schema_from_steps(
    dataset_id: str, steps: Iterable[StepSpec]
) -> Optional[Dict[str, str]]:
    """Return dataset schema from steps.

    Args:
        dataset_id (str): Dataset identifier to inspect.
        steps (Iterable[StepSpec]): Steps that may define schema metadata.

    Returns:
        Optional[Dict[str, str]]: Schema metadata for the dataset when available.
    """
    for step in steps:
        if dataset_id not in step.outputs:
            continue
        schema_name = step.metadata.get('schema.name') if step.metadata else None
        schema_version = step.metadata.get('schema.version') if step.metadata else None
        if schema_name or schema_version:
            return {
                'name': str(schema_name or 'unknown'),
                'version': str(schema_version or 'unknown'),
            }
    return None
