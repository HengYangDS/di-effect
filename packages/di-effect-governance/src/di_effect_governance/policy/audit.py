"""Audit event helpers.

Responsibility: Normalize audit events for governance workflows.
Usage: Use to capture audit payloads.
Boundary: Does not emit to audit sinks.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_stdlib.runtime.time import utc_now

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
    """Build a minimal audit event payload."""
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
    """Return the current UTC timestamp in ISO-like format."""
    return utc_now(suffix='')


def _normalize_actor(actor: object) -> str:
    """Normalize an audit actor identifier."""
    return normalize_non_empty_str(actor, field='actor')


def _normalize_asset(asset: object) -> str:
    """Normalize an audit asset identifier."""
    if isinstance(asset, DataAssetRef):
        return normalize_non_empty_str(asset.key, field='asset')
    return normalize_non_empty_str(asset, field='asset')
