"""Data map health projections for example and tooling flows."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Mapping
from typing import MutableMapping
from typing import Optional

<<<<<<< HEAD
from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.io.text import write_text
||||||| cdf0a5b61
=======
from di_effect_stdlib.config.loaders.files import write_json_mapping
>>>>>>> dev

# ============================================================================
# Exports
# ============================================================================

__all__ = ['DEFAULT_HOT_PATH_HEALTH', 'apply_health_template', 'write_data_map_snapshot']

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

DEFAULT_HOT_PATH_HEALTH = {
    'health_score': 92,
    'health_status': 'green',
    'backlog_limit_rows': 100000,
    'sla': DEFAULT_SLA,
    'alerts': DEFAULT_ALERTS,
}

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
                for field in ('health_score', 'health_status', 'backlog_limit_rows'):
                    if field in entry['health']:
                        item[field] = entry['health'][field]
                break
    return snapshot


def write_data_map_snapshot(path: Path, snapshot: Mapping[str, object]) -> Path:
    """Write a data map snapshot to disk."""
    target = Path(path).expanduser()
<<<<<<< HEAD
    write_text(
        target,
        dump_json_document(snapshot, indent=2, sort_keys=True),
        encoding='utf-8',
        ensure_parent=True,
    )
||||||| cdf0a5b61
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(snapshot, indent=2, sort_keys=True),
        encoding='utf-8',
    )
=======
    write_json_mapping(target, snapshot, ensure_parent=True)
>>>>>>> dev
    return target


# ============================================================================
# Helpers
# ============================================================================


def _build_health_entry(
    dataset_id: str, sla: Optional[Mapping[str, object]]
) -> Mapping[str, object]:
    """Build a health entry payload for a dataset."""
    health_payload = _merge_sla(sla)
    return {'dataset': dataset_id, 'health': health_payload}


def _merge_sla(sla: Optional[Mapping[str, object]]) -> Mapping[str, object]:
    """Merge SLA overrides into the default health payload."""
    payload = {
        'health_score': DEFAULT_HOT_PATH_HEALTH['health_score'],
        'health_status': DEFAULT_HOT_PATH_HEALTH['health_status'],
        'backlog_limit_rows': DEFAULT_HOT_PATH_HEALTH['backlog_limit_rows'],
        'sla': dict(DEFAULT_SLA),
        'alerts': list(DEFAULT_ALERTS),
    }
    alerts = payload['alerts']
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
    payload['alerts'] = alerts
    return payload
