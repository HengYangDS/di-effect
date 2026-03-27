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
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.env import resolve_tools_env_file

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _resolve_openlineage_endpoint() -> str:
    """Resolve the OpenLineage endpoint from env or canonical tools env files."""
    endpoint = str(get_env('DI_EFFECT_OPENLINEAGE_URL', default='') or '').strip()
    if endpoint:
        return endpoint
    env_path = resolve_tools_env_file(REPO_ROOT)
    if env_path is not None and env_path.is_file():
        endpoint = str(load_env_file(env_path).get('DI_EFFECT_OPENLINEAGE_URL') or '').strip()
        if endpoint:
            return endpoint
    raise RuntimeError('DI_EFFECT_OPENLINEAGE_URL is required')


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
    endpoint = _resolve_openlineage_endpoint()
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
