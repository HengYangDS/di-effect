"""Data Platform Stage 2 PoC: Multi-source fusion and CDC/PIT recovery.

Responsibility: Demonstrate multi-source fusion and PIT recovery using IR-first principles.
Usage: Run via python -m examples.solutions.data_platform.stage_2_poc
"""

import json
from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import List


def simulate_fusion(source_a: List[Dict], source_b: List[Dict]) -> List[Dict]:
    """Fuse two data sources by common key."""
    lookup = {item['id']: item for item in source_a}
    fused = []
    for item in source_b:
        base = lookup.get(item['id'], {})
        combined = {**base, **item}
        combined['fused_at'] = datetime.now(timezone.utc).isoformat()
        fused.append(combined)
    return fused


def simulate_pit_recovery(chronicle: List[Dict], pit: datetime) -> List[Dict]:
    """Recover state at a specific point in time from chronicle events."""
    state = {}
    for event in chronicle:
        event_ts = datetime.fromisoformat(event['ts'].replace('Z', '+00:00'))
        if event_ts > pit:
            continue
        if event['type'] == 'upsert':
            state[event['id']] = event['data']
        elif event['type'] == 'delete':
            state.pop(event['id'], None)
    return list(state.values())


def run_poc():
    """Run the Stage 2 PoC demonstration."""
    print('--- Data Platform Stage 2 PoC ---')

    # 1. Multi-source fusion
    source_a = [{'id': 1, 'name': 'Alpha'}, {'id': 2, 'name': 'Beta'}]
    source_b = [{'id': 1, 'value': 100}, {'id': 2, 'value': 200}]
    fused = simulate_fusion(source_a, source_b)
    print(f'Fused Data: {json.dumps(fused, indent=2)}')

    # 2. CDC/PIT PoC
    chronicle = [
        {'ts': '2026-04-14T10:00:00Z', 'type': 'upsert', 'id': 1, 'data': {'val': 10}},
        {'ts': '2026-04-14T10:05:00Z', 'type': 'upsert', 'id': 2, 'data': {'val': 20}},
        {'ts': '2026-04-14T10:10:00Z', 'type': 'upsert', 'id': 1, 'data': {'val': 15}},  # Change
    ]

    pit = datetime(2026, 4, 14, 10, 7, 0, tzinfo=timezone.utc)
    recovered = simulate_pit_recovery(chronicle, pit)
    print(f'State at {pit.isoformat()}: {json.dumps(recovered, indent=2)}')

    # 3. Verify PIT
    assert len(recovered) == 2
    # At 10:07, id 1 should have val 10, not 15
    val_1 = next(item['val'] for item in recovered if item.get('val') == 10)
    assert val_1 == 10
    print('PIT Recovery Verified.')


if __name__ == '__main__':
    run_poc()
