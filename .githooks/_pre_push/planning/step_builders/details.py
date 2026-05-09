"""Private pre-push planning detail helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Optional

from _hook.repo.surfaces.policy import load_execution_boundary_step_ids

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushPlanDetails:
    """Normalized detail strings for one pre-push execution plan."""

    strict: str
    full_policy: str
    hardening: str
    routing: str
    integration: str


def _load_host_safe_predicate(*, policy_key: str) -> Callable[[str], bool]:
    """Return one host-safe step predicate for one execution-boundary policy key."""
    host_safe_step_ids = load_execution_boundary_step_ids(policy_key)
    return lambda step_id: str(step_id or '').strip() in host_safe_step_ids


def _require_governance_manifest(governance_manifest_rel_path: Optional[str]) -> str:
    """Return one validated governance-manifest path for semantic pre-push steps."""
    token = str(governance_manifest_rel_path or '').strip()
    if not token:
        raise RuntimeError('pre-push semantic steps require front-loaded governance facts')
    return token


def _pre_push_detail_bundle(
    *,
    strict_mode: bool,
    run_hardening: bool,
    template_checks_required: bool,
    full_policy_required: bool,
) -> _PrePushPlanDetails:
    """Return normalized detail strings for one pre-push execution plan."""
    integration_detail = (
        'strict mode owns semantic validation'
        if strict_mode
        else 'template-sensitive changes present'
        if template_checks_required
        else 'no template-sensitive changes'
    )
    return _PrePushPlanDetails(
        strict='strict mode requested' if strict_mode else 'strict mode not requested',
        full_policy=(
            'governance-critical path changed'
            if full_policy_required
            else 'no governance-critical full-policy trigger'
        ),
        hardening=(
            'strict or hardening mode requested'
            if run_hardening
            else 'hardening mode not requested'
        ),
        routing='front-loaded governance facts resolved',
        integration=integration_detail,
    )
