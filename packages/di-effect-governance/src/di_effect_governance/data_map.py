"""Governance data map views.

Responsibility: Shape data map views for access control decisions.
Usage: Use to combine lineage and access overlays.
Boundary: Does not crawl source systems.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.lineage import LineageEdge
from di_effect_core.graph.lineage import build_lineage_kernel
from di_effect_governance.access import AccessDecision
from di_effect_governance.access import AccessPolicy
from di_effect_governance.audit import build_audit_event
from di_effect_governance.redaction import normalize_redact_keys
from di_effect_governance.redaction import redact_record

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DATA_MAP_ROLES',
    'DataMapViewResult',
    'compute_data_map_impact',
    'compute_data_map_upstream',
    'build_data_map_access_event',
    'build_data_map_view',
    'diff_data_map_snapshots',
]

# ============================================================================
# Types and Constants
# ============================================================================

DATA_MAP_ROLES = ('viewer', 'owner', 'auditor')

_BASE_FIELDS = (
    'id',
    'owner',
    'tier',
    'region',
    'schema',
    'inputs',
    'outputs',
)

_OWNER_PREFIXES = ('quality.', 'obs.', 'release.', 'ownership.')
_AUDITOR_PREFIXES = ('ownership.', 'audit.', 'impact.', 'release.')

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataMapViewResult:
    """Filtered data map view and audit events.

    Attributes:
        view (Mapping[str, object]): Filtered data map view payload.
        events (Tuple[Mapping[str, object], ...]): Audit events emitted while building the view.
    """

    view: Mapping[str, object]
    events: Tuple[Mapping[str, object], ...]


def build_data_map_access_event(
    *,
    actor: object,
    dataset_id: object,
    role: str,
    decision: AccessDecision,
    env: Optional[str] = None,
    timestamp: Optional[str] = None,
) -> Mapping[str, object]:
    """Build a governance audit event for data map access.

    Args:
        actor (object): Actor requesting the data map view.
        dataset_id (object): Dataset identifier being evaluated.
        role (str): Requested data map role.
        decision (AccessDecision): Access policy decision for the dataset.
        env (Optional[str]): Optional environment name.
        timestamp (Optional[str]): Optional event timestamp override.

    Returns:
        Mapping[str, object]: Governance audit event payload.
    """
    metadata = {
        'role': role,
        'decision': 'allow' if decision.allowed else 'deny',
    }
    if decision.reason:
        metadata['reason'] = decision.reason
    if env is not None:
        metadata['env'] = str(env)
    return build_audit_event(
        'data_map.view',
        actor=actor,
        asset=str(dataset_id),
        metadata=metadata,
        timestamp=timestamp,
    )


def build_data_map_view(  # noqa: C901
    snapshot: Mapping[str, object],
    *,
    role: str,
    actor: Optional[object] = None,
    access_policy: Optional[AccessPolicy] = None,
    env: Optional[str] = None,
    redaction_keys: Optional[object] = None,
    include_denied: bool = False,
    timestamp: Optional[str] = None,
) -> DataMapViewResult:
    """Filter a data map snapshot by role/access policy and redact fields.

    Args:
        snapshot (Mapping[str, object]): Data map snapshot to filter.
        role (str): Requested view role.
        actor (Optional[object]): Optional actor used for audit events.
        access_policy (Optional[AccessPolicy]): Optional access policy for dataset evaluation.
        env (Optional[str]): Optional environment name.
        redaction_keys (Optional[object]): Optional redaction key configuration.
        include_denied (bool): Whether denied datasets should still be included.
        timestamp (Optional[str]): Optional event timestamp override.

    Returns:
        DataMapViewResult: Filtered view payload and emitted audit events.
    """
    role_value = _normalize_role(role)
    redact_keys = normalize_redact_keys(redaction_keys)

    datasets_raw = snapshot.get('datasets', [])
    lineage_raw = snapshot.get('lineage', [])
    datasets_out = []
    events = []
    allowed_ids = set()

    for dataset in datasets_raw if isinstance(datasets_raw, Iterable) else ():
        if not isinstance(dataset, Mapping):
            continue
        dataset_id = dataset.get('id')
        decision = AccessDecision(True)
        if access_policy is not None:
            context = _dataset_context(dataset)
            decision = access_policy.evaluate(
                role=role_value,
                tier=context.get('catalog.tier'),
                classification=context.get('governance.classification'),
                region=context.get('governance.region'),
                env=env,
            )
        if actor is not None and dataset_id is not None:
            events.append(
                build_data_map_access_event(
                    actor=actor,
                    dataset_id=dataset_id,
                    role=role_value,
                    decision=decision,
                    env=env,
                    timestamp=timestamp,
                )
            )
        if not decision.allowed and not include_denied:
            continue

        filtered = _select_dataset_fields(dataset, role=role_value)
        if redact_keys:
            filtered = dict(redact_record(filtered, keys=redact_keys))
        datasets_out.append(filtered)
        if dataset_id is not None:
            allowed_ids.add(str(dataset_id))

    lineage_out = []
    for edge in lineage_raw if isinstance(lineage_raw, Iterable) else ():
        if not isinstance(edge, Mapping):
            continue
        src = edge.get('from')
        dst = edge.get('to')
        if src in allowed_ids and dst in allowed_ids:
            lineage_out.append(dict(edge))

    view: Dict[str, object] = {
        'datasets': datasets_out,
        'lineage': lineage_out,
    }
    snapshot_time = snapshot.get('snapshot_time')
    if snapshot_time is not None:
        view['snapshot_time'] = snapshot_time
    release_version = snapshot.get('release_version')
    if release_version is not None and role_value in ('owner', 'auditor'):
        view['release_version'] = release_version

    return DataMapViewResult(view=view, events=tuple(events))


def diff_data_map_snapshots(
    previous: Mapping[str, object],
    current: Mapping[str, object],
) -> Mapping[str, object]:
    """Compute a minimal diff between two data map snapshots.

    Args:
        previous (Mapping[str, object]): Previous snapshot payload.
        current (Mapping[str, object]): Current snapshot payload.

    Returns:
        Mapping[str, object]: Minimal diff payload between the snapshots.
    """
    prev_index = _index_datasets(previous)
    curr_index = _index_datasets(current)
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
        if prev_ds.get('schema') != curr_ds.get('schema'):
            schema_changes.append(
                {
                    'id': dataset_id,
                    'before': prev_ds.get('schema'),
                    'after': curr_ds.get('schema'),
                }
            )
        if prev_ds.get('owner') != curr_ds.get('owner'):
            owner_changes.append(
                {
                    'id': dataset_id,
                    'before': prev_ds.get('owner'),
                    'after': curr_ds.get('owner'),
                }
            )
        if prev_ds.get('tier') != curr_ds.get('tier'):
            tier_changes.append(
                {
                    'id': dataset_id,
                    'before': prev_ds.get('tier'),
                    'after': curr_ds.get('tier'),
                }
            )
        if prev_ds.get('classification') != curr_ds.get('classification'):
            classification_changes.append(
                {
                    'id': dataset_id,
                    'before': prev_ds.get('classification'),
                    'after': curr_ds.get('classification'),
                }
            )

    prev_edges = _edge_set(previous)
    curr_edges = _edge_set(current)
    added_edges = sorted(curr_edges - prev_edges)
    removed_edges = sorted(prev_edges - curr_edges)

    return {
        'datasets.added': added_datasets,
        'datasets.removed': removed_datasets,
        'schema.changed': schema_changes,
        'owner.changed': owner_changes,
        'tier.changed': tier_changes,
        'classification.changed': classification_changes,
        'lineage.added': [{'from': src, 'to': dst} for src, dst in added_edges],
        'lineage.removed': [{'from': src, 'to': dst} for src, dst in removed_edges],
    }


def compute_data_map_impact(snapshot: Mapping[str, object], dataset_id: str) -> Tuple[str, ...]:
    """Compute transitive downstream impact for a dataset.

    Args:
        snapshot (Mapping[str, object]): Data map snapshot to inspect.
        dataset_id (str): Dataset identifier whose downstream impact should be traversed.

    Returns:
        Tuple[str, ...]: Sorted downstream dataset identifiers.
    """
    dataset_id = str(dataset_id)
    return _lineage_kernel(snapshot).reachable((dataset_id,))


def compute_data_map_upstream(snapshot: Mapping[str, object], dataset_id: str) -> Tuple[str, ...]:
    """Compute transitive upstream dependencies for a dataset.

    Args:
        snapshot (Mapping[str, object]): Data map snapshot to inspect.
        dataset_id (str): Dataset identifier whose upstream dependencies should be traversed.

    Returns:
        Tuple[str, ...]: Sorted upstream dataset identifiers.
    """
    dataset_id = str(dataset_id)
    return _lineage_kernel(snapshot).reachable((dataset_id,), direction='incoming')


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_role(role: str) -> str:
    """Normalize role.

    Args:
        role (str): Requested data map role.

    Returns:
        str: Normalized role value.

    Raises:
        ValueError: If the role is unsupported.
    """
    role_value = str(role).strip().lower()
    if role_value not in DATA_MAP_ROLES:
        raise ValueError(f'unsupported data map role: {role}')
    return role_value


def _dataset_context(dataset: Mapping[str, object]) -> Mapping[str, Optional[str]]:
    """Return dataset context.

    Args:
        dataset (Mapping[str, object]): Dataset mapping extracted from a snapshot.

    Returns:
        Mapping[str, Optional[str]]: Normalized context values used for access evaluation.
    """
    tier = dataset.get('tier')
    classification = dataset.get('classification')
    region = dataset.get('region') or dataset.get('governance.region')
    return {
        'catalog.tier': str(tier) if tier is not None else None,
        'governance.classification': str(classification) if classification is not None else None,
        'governance.region': str(region) if region is not None else None,
    }


def _select_dataset_fields(dataset: Mapping[str, object], *, role: str) -> Dict[str, object]:
    """Select dataset fields.

    Args:
        dataset (Mapping[str, object]): Dataset mapping extracted from a snapshot.
        role (str): View role controlling which fields remain visible.

    Returns:
        Dict[str, object]: Filtered dataset payload.
    """
    allowed = set(_BASE_FIELDS)
    prefixes: Tuple[str, ...] = ()
    if role in ('owner', 'auditor'):
        allowed.add('classification')
    if role == 'owner':
        prefixes = _OWNER_PREFIXES
    elif role == 'auditor':
        prefixes = _AUDITOR_PREFIXES

    filtered: Dict[str, object] = {}
    for key, value in dataset.items():
        if key in allowed:
            filtered[key] = value
            continue
        if prefixes and any(str(key).startswith(prefix) for prefix in prefixes):
            filtered[key] = value
    return filtered


def _index_datasets(snapshot: Mapping[str, object]) -> Dict[str, Mapping[str, object]]:
    """Return a dataset index for a snapshot.

    Args:
        snapshot (Mapping[str, object]): Data map snapshot containing datasets.

    Returns:
        Dict[str, Mapping[str, object]]: Dataset index keyed by dataset id.
    """
    datasets = snapshot.get('datasets', [])
    index: Dict[str, Mapping[str, object]] = {}
    for dataset in datasets if isinstance(datasets, Iterable) else ():
        if not isinstance(dataset, Mapping):
            continue
        dataset_id = dataset.get('id')
        if dataset_id is None:
            continue
        index[str(dataset_id)] = dataset
    return index


def _edge_set(snapshot: Mapping[str, object]) -> set:
    """Return lineage edge pairs for a snapshot.

    Args:
        snapshot (Mapping[str, object]): Data map snapshot containing lineage edges.

    Returns:
        set: Edge pairs as `(from, to)` tuples.
    """
    edges = snapshot.get('lineage', [])
    pairs = set()
    for edge in edges if isinstance(edges, Iterable) else ():
        if not isinstance(edge, Mapping):
            continue
        src = edge.get('from')
        dst = edge.get('to')
        if src is None or dst is None:
            continue
        pairs.add((str(src), str(dst)))
    return pairs


def _lineage_kernel(snapshot: Mapping[str, object]) -> GraphKernel:
    """Build one lineage graph kernel from a snapshot."""
    edge_pairs = _edge_set(snapshot)
    return build_lineage_kernel(
<<<<<<< HEAD
        (
            LineageEdge(upstream=src, downstream=dst)
            for src, dst in sorted(edge_pairs)
        ),
||||||| cdf0a5b61
def _build_downstream_index(snapshot: Mapping[str, object]) -> Dict[str, set]:
    """Build downstream index.

    Args:
        snapshot (Mapping[str, object]): Data map snapshot containing lineage edges.

    Returns:
        Dict[str, set]: Downstream adjacency index keyed by source dataset id.
    """
    downstream: Dict[str, set] = {}
    for src, dst in _edge_set(snapshot):
        downstream.setdefault(src, set()).add(dst)
    return downstream


def _build_upstream_index(snapshot: Mapping[str, object]) -> Dict[str, set]:
    """Build upstream index.

    Args:
        snapshot (Mapping[str, object]): Data map snapshot containing lineage edges.

    Returns:
        Dict[str, set]: Upstream adjacency index keyed by destination dataset id.
    """
    upstream: Dict[str, set] = {}
    for src, dst in _edge_set(snapshot):
        upstream.setdefault(dst, set()).add(src)
    return upstream


def _traverse_index(index: Dict[str, set], start: str) -> Tuple[str, ...]:
    """Traverse an adjacency index from a starting dataset.

    Args:
        index (Dict[str, set]): Adjacency index to traverse.
        start (str): Starting dataset identifier.

    Returns:
        Tuple[str, ...]: Sorted reachable dataset identifiers.
    """
    seen = set()
    queue = [start]
    while queue:
        current = queue.pop(0)
        for neighbor in index.get(current, set()):
            if neighbor in seen:
                continue
            seen.add(neighbor)
            queue.append(neighbor)
    return tuple(sorted(seen))
=======
        (LineageEdge(upstream=src, downstream=dst) for src, dst in sorted(edge_pairs)),
>>>>>>> dev
        asset_ids=tuple(sorted(_index_datasets(snapshot))),
    )
