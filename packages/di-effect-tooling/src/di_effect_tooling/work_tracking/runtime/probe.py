"""Work-tracking runtime probe helpers.

Responsibility: Report whether a work provider requires an auxiliary local runtime probe.
Usage: Import from bootstrap, doctor, or provider-status CLIs before MCP operations.
Boundary: Pure payload construction only; no provider API requests or socket probing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_tooling.work_tracking.runtime.provider import resolve_work_provider_name

# ============================================================================
# Public API
# ============================================================================


def resolve_work_provider_runtime_probe(
    provider: Optional[str] = None,
    *,
    environ: Optional[Mapping[str, str]] = None,
    timeout_seconds: float = 1.0,
) -> Dict[str, object]:
    """Resolve one provider runtime reachability payload."""
    del timeout_seconds
    del environ
    provider_name = resolve_work_provider_name(provider)
    return {
        'provider': provider_name,
        'runtime_check_required': False,
        'runtime_checked': False,
        'runtime_ready': True,
        'runtime_local_endpoint': False,
        'runtime_endpoint': '',
        'runtime_host': '',
        'runtime_port': 0,
        'runtime_detail': 'provider does not require a local runtime probe',
        'runtime_auth_check_required': False,
        'runtime_auth_checked': False,
        'runtime_auth_ready': True,
        'runtime_auth_advisory_only': False,
        'runtime_auth_endpoint': '',
        'runtime_auth_host': '',
        'runtime_auth_port': 0,
        'runtime_auth_detail': '',
    }


def render_work_provider_runtime_probe_summary(payload: Mapping[str, object]) -> str:
    """Render one human-facing runtime probe summary."""
    endpoint = str(payload.get('runtime_endpoint') or '').strip()
    detail = str(payload.get('runtime_detail') or '').strip() or '-'
    if bool(payload.get('runtime_checked')):
        status = 'reachable' if bool(payload.get('runtime_ready')) else 'unreachable'
        if endpoint:
            return f'{endpoint} {status}: {detail}'
        return f'{status}: {detail}'
    if endpoint:
        return f'{endpoint} not probed: {detail}'
    return detail
