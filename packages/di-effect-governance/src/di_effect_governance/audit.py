"""Audit event helpers.

Responsibility: Normalize audit events for governance workflows.
Usage: Use to capture audit payloads.
Boundary: Does not emit to audit sinks.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_governance.assets import DataAssetRef

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_audit_event',
]

# ============================================================================
# Public API
# ============================================================================


def build_audit_event(
    action: str,
    *,
    actor: object,
    asset: object,
    run_id: Optional[str] = None,
    ir: Optional[Mapping[str, object]] = None,
    metadata: Optional[Mapping[str, object]] = None,
    timestamp: Optional[str] = None,
) -> Mapping[str, object]:
    """Build a minimal audit event payload.

    Args:
        action (str): Action label for the audit event.
        actor (object): Actor identifier.
        asset (object): Asset identifier.
        run_id (Optional[str]): Optional run identifier.
        ir (Optional[Mapping[str, object]]): Optional IR envelope payload.
        metadata (Optional[Mapping[str, object]]): Optional metadata mapping.
        timestamp (Optional[str]): Optional timestamp override.

    Returns:
        Mapping[str, object]: Audit event payload.
    """
    payload: Dict[str, object] = {
        'action': normalize_non_empty_str(action, field='action'),
        'actor': _normalize_actor(actor),
        'asset': _normalize_asset(asset),
        'timestamp': timestamp or _utc_iso(),
    }
    if run_id:
        payload['run_id'] = normalize_non_empty_str(run_id, field='run_id')
    if ir:
        payload['ir'] = dict(ir)
    if metadata:
        payload['metadata'] = dict(metadata)
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _utc_iso() -> str:
    """Return the current UTC timestamp in ISO-like format.

    Returns:
        str: Current UTC timestamp formatted for audit events.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')


def _normalize_actor(actor: object) -> str:
    """Normalize an audit actor identifier.

    Args:
        actor (object): Actor identifier value.

    Returns:
        str: Normalized actor identifier.
    """
    return normalize_non_empty_str(actor, field='actor')


def _normalize_asset(asset: object) -> str:
    """Normalize an audit asset identifier.

    Args:
        asset (object): Asset identifier value or asset reference.

    Returns:
        str: Normalized asset identifier.
    """
    if isinstance(asset, DataAssetRef):
        return normalize_non_empty_str(asset.key, field='asset')
    return normalize_non_empty_str(asset, field='asset')
