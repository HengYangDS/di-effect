"""Audit event helpers for governance workflows."""

from datetime import datetime
from datetime import timezone
from typing import Mapping
from typing import Optional

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_governance.assets import DataAssetRef

__all__ = [
    'build_audit_event',
]


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')


def _normalize_actor(actor: object) -> str:
    return normalize_non_empty_str(actor, field='actor')


def _normalize_asset(asset: object) -> str:
    if isinstance(asset, DataAssetRef):
        return normalize_non_empty_str(asset.key, field='asset')
    return normalize_non_empty_str(asset, field='asset')


def build_audit_event(
    action: str,
    *,
    actor: object,
    asset: object,
    run_id: Optional[str] = None,
    metadata: Optional[Mapping[str, object]] = None,
    timestamp: Optional[str] = None,
) -> Mapping[str, object]:
    """Build a minimal audit event payload."""
    payload = {
        'action': normalize_non_empty_str(action, field='action'),
        'actor': _normalize_actor(actor),
        'asset': _normalize_asset(asset),
        'timestamp': timestamp or _utc_iso(),
    }
    if run_id:
        payload['run_id'] = normalize_non_empty_str(run_id, field='run_id')
    if metadata:
        payload['metadata'] = dict(metadata)
    return payload
