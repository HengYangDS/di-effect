"""Data map snapshot helpers."""

from datetime import datetime
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_data.pipeline import PipelineSpec
from di_effect_data.pipeline import StepSpec


def _normalize_release_version(specs: Sequence[PipelineSpec]) -> Optional[str]:
    versions = {spec.metadata.get('release.version') for spec in specs if spec.metadata}
    versions.discard(None)
    if len(versions) == 1:
        value = versions.pop()
        if value is not None:
            return str(value)
    return None


def _collect_lineage_edges(
    spec: PipelineSpec,
    *,
    release_version: Optional[str],
) -> Tuple[Dict[str, object], ...]:
    edges = []
    for step in spec.steps:
        if not step.inputs or not step.outputs:
            continue
        for input_ds in step.inputs:
            for output_ds in step.outputs:
                entry = {
                    'from': input_ds,
                    'to': output_ds,
                    'pipeline': spec.name,
                    'step': step.name,
                }
                if release_version:
                    entry['release_version'] = release_version
                edges.append(entry)
    return tuple(edges)


def _dataset_schema_from_steps(dataset_id: str, steps: Iterable[StepSpec]) -> Optional[Dict[str, str]]:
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


def build_data_map_snapshot(
    specs: Sequence[PipelineSpec],
    *,
    snapshot_time: Optional[str] = None,
    release_version: Optional[str] = None,
    dataset_overrides: Optional[Mapping[str, Mapping[str, object]]] = None,
) -> Dict[str, object]:
    if isinstance(specs, PipelineSpec):
        specs = (specs,)
    if not specs:
        raise ValueError('specs must be non-empty')
    if snapshot_time is None:
        snapshot_time = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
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
    datasets = []
    for dataset_id in sorted(dataset_ids):
        override = overrides.get(dataset_id, {})
        spec = producers.get(dataset_id) or specs[0]
        pipeline_meta = spec.metadata or {}
        owner = override.get('owner') or pipeline_meta.get('catalog.owner') or pipeline_meta.get('ownership.team')
        tier = override.get('tier') or pipeline_meta.get('catalog.tier')
        classification = override.get('classification') or pipeline_meta.get('governance.classification')
        schema = override.get('schema')
        if not isinstance(schema, Mapping):
            schema = _dataset_schema_from_steps(dataset_id, spec.steps)
        if not isinstance(schema, Mapping):
            schema = {'name': 'unknown', 'version': 'unknown'}
        dataset_entry = {
            'id': dataset_id,
            'owner': str(owner or 'unknown'),
            'tier': str(tier or 'unknown'),
            'schema': {
                'name': str(schema.get('name', 'unknown')),
                'version': str(schema.get('version', 'unknown')),
            },
            'inputs': [],
            'outputs': [],
        }
        if classification is not None:
            dataset_entry['classification'] = str(classification)
        datasets.append(dataset_entry)

    upstream_map: Dict[str, set] = {dataset['id']: set() for dataset in datasets}
    downstream_map: Dict[str, set] = {dataset['id']: set() for dataset in datasets}
    for edge in lineage:
        upstream_map.setdefault(edge['to'], set()).add(edge['from'])
        downstream_map.setdefault(edge['from'], set()).add(edge['to'])

    for dataset in datasets:
        dataset_id = dataset['id']
        dataset['inputs'] = sorted(upstream_map.get(dataset_id, set()))
        dataset['outputs'] = sorted(downstream_map.get(dataset_id, set()))

    payload: Dict[str, object] = {
        'snapshot_time': snapshot_time,
        'datasets': datasets,
        'lineage': lineage,
    }
    if release_version:
        payload['release_version'] = release_version
    return payload


__all__ = [
    'build_data_map_snapshot',
]
