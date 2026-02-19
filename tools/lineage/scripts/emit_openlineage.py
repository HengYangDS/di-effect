"""Emit a sample OpenLineage event to Marquez."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from urllib.request import Request
from urllib.request import urlopen

from di_effect_governance.openlineage import openlineage_run_event

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_pythonpath() -> None:
    """Internal helper for bootstrap pythonpath."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    packages_dir = REPO_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


def main() -> int:
    event = openlineage_run_event(
        'COMPLETE',
        run_id='run-2026-02-05',
        job_name='a_share_daily_e2e',
        inputs=('mysql.a_share_daily',),
        outputs=('ddb.a_share_daily_zipper', 'factor_daily'),
    )
    payload = json.dumps(event).encode('utf-8')
    request = Request(
        'http://localhost:5000/api/v1/lineage',
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urlopen(request) as response:
        response.read()
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

# ============================================================================
# Module State
# ============================================================================

_BOOTSTRAP = _bootstrap_pythonpath()
