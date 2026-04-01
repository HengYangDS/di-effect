"""Opportunity-sync provider helpers.

Responsibility: Keep local-first provider resolution and degraded bootstrap messaging consistent across opportunity task sync entrypoints.
Usage: Call from local-first sync scripts to resolve provider choice and apply downgrade rules.
Boundary: Pure provider-status interpretation only; no adapter IO.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_AUTO_PROVIDER',
    'auto_work_provider_candidates',
    'format_apply_downgrade_from_state_error',
    'format_state_warning',
    'resolve_work_provider',
    'resolve_work_provider_status_for_args',
    'state_bootstrap_blocks_apply',
]

# ============================================================================
# Public API
# ============================================================================

DEFAULT_AUTO_PROVIDER = 'auto'


def format_state_warning(provider_name: str, metadata: Dict[str, object]) -> str:
    """Return one operator-facing warning when provider state bootstrap is degraded.

    Args:
        provider_name (str): Active provider name.
        metadata (Dict[str, object]): Provider state metadata.

    Returns:
        str: Warning text, or an empty string.
    """
    message = str(metadata.get('state_error') or '').strip()
    if not message:
        return ''
    category = str(metadata.get('state_error_category') or 'unknown').strip() or 'unknown'
    return (
        'state bootstrap degraded for provider `{0}` ({1}); planning continues with empty task '
        'state.'
    ).format(provider_name, category)


def state_bootstrap_blocks_apply(metadata: Dict[str, object]) -> bool:
    """Return whether provider state bootstrap is too degraded for safe apply.

    Args:
        metadata (Dict[str, object]): Provider state metadata.

    Returns:
        bool: `True` when apply should downgrade to dry-run.
    """
    return bool(str(metadata.get('state_error') or '').strip())


def format_apply_downgrade_from_state_error(
    provider_name: str,
    metadata: Dict[str, object],
) -> str:
    """Describe why apply is downgraded to dry-run after state bootstrap failure.

    Args:
        provider_name (str): Active provider name.
        metadata (Dict[str, object]): Provider state metadata.

    Returns:
        str: Operator-facing downgrade text.
    """
    category = str(metadata.get('state_error_category') or 'unknown').strip() or 'unknown'
    return (
        'apply disabled because provider `{0}` state bootstrap is unavailable ({1}); '
        'forcing dry-run.'
    ).format(provider_name, category)


def auto_work_provider_candidates(baseline: Dict[str, object]) -> List[str]:
    """Return stable provider order for local-first auto resolution.

    Args:
        baseline (Dict[str, object]): Baseline provider-status payload.

    Returns:
        List[str]: Ordered provider candidates.
    """
    ordered: List[str] = []
    allowed_providers = baseline.get('allowed_providers')
    candidate_tail = list(allowed_providers) if isinstance(allowed_providers, (list, tuple)) else []
    for candidate in (
        'control_plane',
        baseline.get('default_provider'),
        baseline.get('single_master_provider'),
        *candidate_tail,
    ):
        token = str(candidate or '').strip().lower()
        if token and token not in ordered:
            ordered.append(token)
    return ordered


def resolve_work_provider(
    args: SimpleNamespace,
    *,
    resolve_status: Callable[[Optional[str]], Dict[str, object]],
    auto_provider: str = DEFAULT_AUTO_PROVIDER,
) -> str:
    """Resolve provider for task operations with a control-plane aligned default.

    Args:
        args (SimpleNamespace): CLI/runtime arguments.
        resolve_status (Callable[[Optional[str]], Dict[str, object]]): Status resolver.
        auto_provider (str): Auto-selection token.

    Returns:
        str: Resolved provider name.
    """
    cached = str(getattr(args, 'resolved_work_provider', '') or '').strip().lower()
    if cached:
        return cached
    return (
        str(
            resolve_work_provider_status_for_args(
                args,
                resolve_status=resolve_status,
                auto_provider=auto_provider,
            ).get('provider')
            or ''
        )
        .strip()
        .lower()
    )


def resolve_work_provider_status_for_args(
    args: SimpleNamespace,
    *,
    resolve_status: Callable[[Optional[str]], Dict[str, object]],
    auto_provider: str = DEFAULT_AUTO_PROVIDER,
) -> Dict[str, object]:
    """Resolve provider selection, keeping explicit overrides intact.

    Args:
        args (SimpleNamespace): CLI/runtime arguments.
        resolve_status (Callable[[Optional[str]], Dict[str, object]]): Status resolver.
        auto_provider (str): Auto-selection token.

    Returns:
        Dict[str, object]: Provider-status payload with resolution metadata.
    """
    cached = str(getattr(args, 'resolved_work_provider', '') or '').strip().lower()
    requested = str(getattr(args, 'work_provider', auto_provider) or '').strip().lower()
    requested = requested or auto_provider
    if cached:
        payload = dict(resolve_status(cached))
        payload['requested_provider'] = requested
        payload['resolution'] = 'cached'
        payload['resolution_reason'] = 'cached_resolved_provider'
        return payload
    if requested != auto_provider:
        payload = dict(resolve_status(requested))
        payload['requested_provider'] = requested
        payload['resolution'] = 'explicit'
        payload['resolution_reason'] = 'explicit_provider'
        return payload
    baseline = dict(resolve_status(None))
    candidates = auto_work_provider_candidates(baseline)
    baseline_provider = str(baseline.get('provider') or '').strip().lower()
    for candidate in candidates:
        payload = baseline if candidate == baseline_provider else dict(resolve_status(candidate))
        if bool(payload.get('ready')):
            payload['requested_provider'] = requested
            payload['resolution'] = 'auto_ready'
            payload['resolution_reason'] = (
                'local_first_control_plane'
                if str(payload.get('provider') or '').strip().lower() == 'control_plane'
                else 'ready_provider'
            )
            payload['resolution_candidates'] = list(candidates)
            return payload
    baseline['requested_provider'] = requested
    baseline['resolution'] = 'auto_fallback'
    baseline['resolution_reason'] = 'policy_default_unready'
    baseline['resolution_candidates'] = list(candidates)
    return baseline
