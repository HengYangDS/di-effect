"""Emit a sample OpenLineage event to Marquez."""

# ============================================================================
# Imports
# ============================================================================

import json  # noqa: I001 - keep section spacing aligned with module layout rules
from pathlib import Path
from urllib.request import Request
from urllib.request import urlopen

# ============================================================================
# Local Imports
# ============================================================================

from di_effect_stdlib.config.env import get_env
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Emit a sample OpenLineage event to the configured endpoint.

    Returns:
        int: Exit code.
    """
    from di_effect_governance.openlineage import openlineage_run_event

    event = openlineage_run_event(
        'COMPLETE',
        run_id='run-2026-02-05',
        job_name='a_share_daily_e2e',
        inputs=('mysql.a_share_daily',),
        outputs=('ddb.a_share_daily_zipper', 'factor_daily'),
    )
    payload = json.dumps(event).encode('utf-8')
    endpoint = get_env('DI_EFFECT_OPENLINEAGE_URL', default='http://host:5000/api/v1/lineage')
    request = Request(
        endpoint,
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urlopen(request) as response:
        response.read()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
