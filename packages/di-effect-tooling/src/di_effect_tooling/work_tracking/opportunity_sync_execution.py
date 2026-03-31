"""Opportunity-sync execution helpers.

Responsibility: Prepare local-first provider execution context and report fields for opportunity sync scripts.
Usage: Call from local-first opportunity sync entrypoints before planning or applying task actions.
Boundary: Provider-state interpretation only; no direct adapter mutations or CLI output.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.work_tracking.opportunity_sync_provider import DEFAULT_AUTO_PROVIDER
from di_effect_tooling.work_tracking.opportunity_sync_provider import (
    format_apply_downgrade_from_state_error,
)
from di_effect_tooling.work_tracking.opportunity_sync_provider import format_state_warning
from di_effect_tooling.work_tracking.opportunity_sync_provider import (
    resolve_work_provider_status_for_args,
)
from di_effect_tooling.work_tracking.opportunity_sync_provider import state_bootstrap_blocks_apply

# ============================================================================
# Exports
# ============================================================================

__all__ = ['build_sync_provider_report_fields', 'prepare_sync_run_context']

# ============================================================================
# Public API
# ============================================================================


def prepare_sync_run_context(
    args: SimpleNamespace,
    *,
    resolve_status: Callable[[Optional[str]], Dict[str, object]],
    provider_capabilities_loader: Callable[[str], Dict[str, object]],
    load_state: Callable[[str], Tuple[Dict[str, Dict], Dict[str, object]]],
    auto_provider: str = DEFAULT_AUTO_PROVIDER,
) -> Dict[str, object]:
    """Prepare one shared provider/apply context for opportunity sync scripts.

    Args:
        args (SimpleNamespace): CLI/runtime arguments.
        resolve_status (Callable[[Optional[str]], Dict[str, object]]): Provider-status resolver.
        provider_capabilities_loader (Callable[[str], Dict[str, object]]): Capability loader.
        load_state (Callable[[str], Tuple[Dict[str, Dict], Dict[str, object]]]): State loader.
        auto_provider (str): Auto-provider token.

    Returns:
        Dict[str, object]: Prepared execution context.
    """
    provider_status = resolve_work_provider_status_for_args(
        args,
        resolve_status=resolve_status,
        auto_provider=auto_provider,
    )
    provider_name = str(provider_status.get('provider') or '')
    requested_provider = str(
        provider_status.get('requested_provider') or getattr(args, 'work_provider', auto_provider)
    )
    resolution = str(provider_status.get('resolution') or '')
    capabilities = dict(provider_capabilities_loader(provider_name))
    notices: List[str] = []
    if resolution not in {'', 'explicit', 'cached'}:
        notices.append(
            'work provider auto-selected: requested={0}, resolved={1}, ready={2}'.format(
                requested_provider,
                provider_name,
                'yes' if bool(provider_status.get('ready')) else 'no',
            )
        )
    state_warning = ''
    state_metadata: Dict[str, object] = {}
    tasks: Dict[str, Dict] = {}
    if bool(capabilities.get('state_supported')):
        tasks, state_metadata = load_state(provider_name)
        state_warning = format_state_warning(provider_name, state_metadata)
        if state_warning:
            notices.append(state_warning)
    else:
        state_warning = (
            'state adapter unsupported for provider `{0}`; planning continues with empty task state.'
        ).format(provider_name)
        notices.append(state_warning)
    apply_requested = bool(getattr(args, 'apply', False))
    apply_effective = apply_requested
    apply_downgrade_reason = ''
    if apply_requested and not bool(capabilities.get('operation_supported')):
        apply_effective = False
        apply_downgrade_reason = (
            'apply disabled because provider `{0}` has no operation adapter yet; forcing dry-run.'
        ).format(provider_name)
        notices.append(apply_downgrade_reason)
    elif apply_requested and state_bootstrap_blocks_apply(state_metadata):
        apply_effective = False
        apply_downgrade_reason = format_apply_downgrade_from_state_error(
            provider_name,
            state_metadata,
        )
        notices.append(apply_downgrade_reason)
    return {
        'provider_status': provider_status,
        'provider_name': provider_name,
        'requested_provider': requested_provider,
        'resolution': resolution or 'explicit',
        'tasks': tasks,
        'state_metadata': state_metadata,
        'state_warning': state_warning,
        'capabilities': capabilities,
        'apply_requested': apply_requested,
        'apply_effective': apply_effective,
        'apply_downgrade_reason': apply_downgrade_reason,
        'notices': notices,
    }


def build_sync_provider_report_fields(context: Dict[str, object]) -> Dict[str, object]:
    """Build stable provider/report fields from one prepared execution context.

    Args:
        context (Dict[str, object]): Prepared execution context.

    Returns:
        Dict[str, object]: Provider/report fields.
    """
    raw_provider_status = context.get('provider_status')
    provider_status = dict(raw_provider_status) if isinstance(raw_provider_status, dict) else {}
    missing_env = provider_status.get('missing_env')
    state_metadata = context.get('state_metadata')
    capabilities = context.get('capabilities')
    return {
        'work_provider': str(context.get('provider_name') or ''),
        'work_provider_requested': str(context.get('requested_provider') or ''),
        'work_provider_resolution': str(context.get('resolution') or 'explicit'),
        'work_provider_resolution_reason': str(provider_status.get('resolution_reason') or ''),
        'work_provider_ready': bool(provider_status.get('ready')),
        'work_provider_missing_env': list(missing_env) if isinstance(missing_env, list) else [],
        'work_provider_status': provider_status,
        'apply_requested': bool(context.get('apply_requested')),
        'apply_effective': bool(context.get('apply_effective')),
        'apply_downgrade_reason': str(context.get('apply_downgrade_reason') or ''),
        'state_warning': str(context.get('state_warning') or ''),
        'provider_state_metadata': dict(state_metadata) if isinstance(state_metadata, dict) else {},
        'provider_capabilities': dict(capabilities) if isinstance(capabilities, dict) else {},
    }
