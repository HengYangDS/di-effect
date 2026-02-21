"""Health metadata helpers for data map snapshots."""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import MutableMapping
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = ['apply_health_template']

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SLA = {
    'latency_ms': 1000,
    'freshness_sec': 60,
    'availability': 0.9999,
}

DEFAULT_ALERTS = [
    {
        'severity': 'critical',
        'condition': 'latency_ms > 1000',
        'action': 'page_oncall',
    },
    {
        'severity': 'warning',
        'condition': 'freshness_sec > 60',
        'action': 'slack_notify',
    },
]

# ============================================================================
# Public API
# ============================================================================


def apply_health_template(
    snapshot: MutableMapping[str, object],
    dataset: str,
    *,
    sla: Optional[Mapping[str, object]] = None,
) -> MutableMapping[str, object]:
    """Apply health metadata to a data map snapshot."""
    if not isinstance(snapshot, MutableMapping):
        raise TypeError('snapshot must be a mutable mapping')
    dataset_id = str(dataset).strip()
    if not dataset_id:
        raise ValueError('dataset must be a non-empty string')

    entry = _build_health_entry(dataset_id, sla)
    health_entries = snapshot.setdefault('health', [])
    if not isinstance(health_entries, list):
        raise TypeError('snapshot health entry must be a list')
    health_entries.append(entry)

    datasets = snapshot.get('datasets')
    if isinstance(datasets, Iterable):
        for item in datasets:
            if not isinstance(item, MutableMapping):
                continue
            if str(item.get('id')) == dataset_id:
                item['health'] = entry['health']
                break
    return snapshot


# ============================================================================
# Private Helpers
# ============================================================================


def _build_health_entry(
    dataset_id: str, sla: Optional[Mapping[str, object]]
) -> Mapping[str, object]:
    health_payload = _merge_sla(sla)
    return {'dataset': dataset_id, 'health': health_payload}


def _merge_sla(sla: Optional[Mapping[str, object]]) -> Mapping[str, object]:
    payload = dict(DEFAULT_SLA)
    alerts = list(DEFAULT_ALERTS)
    if sla:
        if not isinstance(sla, Mapping):
            raise TypeError('sla must be a mapping')
        for key, value in sla.items():
            if key == 'alerts':
                continue
            payload[str(key)] = value
        custom_alerts = sla.get('alerts')
        if isinstance(custom_alerts, list):
            alerts = custom_alerts
    return {'sla': payload, 'alerts': alerts}
