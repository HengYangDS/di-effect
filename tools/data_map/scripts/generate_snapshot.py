"""Generate a data map snapshot for the demo service."""

import json
import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]


def _bootstrap_pythonpath() -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    packages_dir = REPO_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


_bootstrap_pythonpath()

from di_effect_data.data_map import build_data_map_snapshot  # noqa: E402
from di_effect_data.pipeline import pipeline  # noqa: E402
from di_effect_data.pipeline import step  # noqa: E402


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
        if not out_dir.is_absolute():
            out_dir = REPO_ROOT / out_dir
    else:
        out_dir = REPO_ROOT / 'var' / 'tools' / 'data_map'
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / 'data_map.json'
    path.write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
