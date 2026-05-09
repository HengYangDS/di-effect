"""Governance data map views.

Responsibility: Shape data map views for access control decisions.
Usage: Use to combine lineage and access overlays.
Boundary: Does not crawl source systems.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable as IterableABC
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_governance.policy.access import AccessPolicy
from di_effect_governance.policy.access_decision import AccessDecision
from di_effect_governance.policy.audit import build_audit_event
from di_effect_governance.policy.redaction import normalize_redact_keys
from di_effect_governance.policy.redaction import redact_record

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
    """Filtered data map view and audit events."""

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
    """Build a governance audit event for data map access."""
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
    """Filter a data map snapshot by role/access policy and redact fields."""
    role_value = _normalize_role(role)
    redact_keys = normalize_redact_keys(redaction_keys)

    datasets_raw = snapshot.get('datasets', [])
    lineage_raw = snapshot.get('lineage', [])
    datasets_out = []
    events = []
    allowed_ids = set()

    for raw_dataset in datasets_raw if isinstance(datasets_raw, IterableABC) else ():
        dataset = mapping_payload(raw_dataset)
        if not dataset:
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
    for raw_edge in lineage_raw if isinstance(lineage_raw, IterableABC) else ():
        edge = mapping_payload(raw_edge)
        if not edge:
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


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_role(role: str) -> str:
    """Normalize role."""
    role_value = str(role).strip().lower()
    if role_value not in DATA_MAP_ROLES:
        raise ValueError(f'unsupported data map role: {role}')
    return role_value


def _dataset_context(dataset: Mapping[str, object]) -> Mapping[str, Optional[str]]:
    """Return dataset context."""
    tier = dataset.get('tier')
    classification = dataset.get('classification')
    region = dataset.get('region') or dataset.get('governance.region')
    return {
        'catalog.tier': str(tier) if tier is not None else None,
        'governance.classification': str(classification) if classification is not None else None,
        'governance.region': str(region) if region is not None else None,
    }


def _select_dataset_fields(dataset: Mapping[str, object], *, role: str) -> Dict[str, object]:
    """Select dataset fields."""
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
