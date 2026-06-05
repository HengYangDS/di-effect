"""OpenLineage sample emission command.

Responsibility: emit a deterministic sample OpenLineage event to the configured lineage endpoint.
Usage: invoke through `di-effect tools lineage emit-openlineage`.
Boundary: sample event emission only; lineage stack lifecycle stays under `di-effect tools stacks`.
"""

# ============================================================================
# Imports
# ============================================================================

import json  # noqa: I001 - keep section spacing aligned with module layout rules
import sys
from collections.abc import Sequence
from urllib.parse import urlsplit
from urllib.request import Request
from urllib.request import urlopen
from di_effect_core.runtime.clock.protocol import Clock
from di_effect_core.runtime.clock.system import system_clock
from di_effect_stdlib.config.env import get_env
from di_effect_tooling.cli.runtime_support.parsing.no_arguments import parse_no_argument_cli_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.env.files import load_env_file
from di_effect_tooling.repo.env.resolution import resolve_tools_env_file
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_openlineage_endpoint() -> str:
    endpoint = str(get_env('DI_EFFECT_OPENLINEAGE_URL', default='') or '').strip()
    if endpoint:
        return _validate_openlineage_endpoint(endpoint)
    env_path = resolve_tools_env_file(_REPO_ROOT)
    if env_path is not None and env_path.is_file():
        endpoint = str(load_env_file(env_path).get('DI_EFFECT_OPENLINEAGE_URL') or '').strip()
        if endpoint:
            return _validate_openlineage_endpoint(endpoint)
    raise RuntimeError('DI_EFFECT_OPENLINEAGE_URL is required')


def _validate_openlineage_endpoint(endpoint: str) -> str:
    parsed = urlsplit(endpoint)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
        raise RuntimeError('DI_EFFECT_OPENLINEAGE_URL must be an http(s) URL')
    return endpoint


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = build_command_plane_tool_text('tools.lineage.emit-openlineage'),
    clock: Clock | None = None,
) -> int:
    """Emit a sample OpenLineage event to the configured endpoint."""
    parsed = parse_no_argument_cli_args(() if argv is None else argv)
    if parsed.help_requested:
        sys.stdout.write(
            f'Usage: {command_name}\n\n'
            'Emit a sample OpenLineage event to the configured endpoint.\n'
        )
        return 0
    if parsed.error:
        sys.stderr.write(parsed.error + '\n')
        return 2

    from di_effect_governance.lineage.openlineage import openlineage_run_event

    active_clock = system_clock() if clock is None else clock
    event = openlineage_run_event(
        'COMPLETE',
        run_id='run-2026-02-05',
        job_name='a_share_daily_e2e',
        inputs=('mysql.a_share_daily',),
        outputs=('ddb.a_share_daily_zipper', 'factor_daily'),
        event_time=active_clock.utc_now().isoformat(),
    )
    payload = json.dumps(event).encode('utf-8')
    endpoint = _resolve_openlineage_endpoint()
    request = Request(  # noqa: S310 - endpoint is constrained to HTTP(S) below.
        endpoint,
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urlopen(request) as response:  # noqa: S310 - Request target was scheme-validated.
        response.read()
    return 0
