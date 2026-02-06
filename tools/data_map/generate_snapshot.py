"""Generate a data map snapshot for the demo service."""

import json
import os
from datetime import datetime
from datetime import timezone
from pathlib import Path

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step


@step(outputs=('raw_bars',))
def extract_raw() -> int:
    return 1


@step(inputs=('raw_bars',), outputs=('factor_daily',))
def compute_factor(value: int) -> int:
    return value + 1


def main() -> int:
    spec = (
        pipeline(
            'a_share_data_map',
            metadata={
                'catalog.owner': 'quant-platform',
                'catalog.tier': 'gold',
                'governance.classification': 'internal',
                'release.version': 'v1',
            },
        )
        .steps(extract_raw, compute_factor)
        .build()
    )
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    base = os.getenv('DI_EFFECT_DATA_MAP_OUT_DIR')
    if base:
        out_dir = Path(base)
    else:
        out_dir = Path(__file__).resolve().parent / 'var'
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / 'data_map.json'
    path.write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
