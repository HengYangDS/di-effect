"""Policy execution progress evidence helpers.

Responsibility: emit bounded progress messages for policy steps that can spend visible time in preflight probes.
Usage: import from policy execution control before running sequential preflight-enabled steps.
Boundary: progress evidence only; scheduling, step execution, and timing stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.policy.runtime.step_policy.registry import (
    resolve_policy_runtime_preflight_policy,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def emit_policy_step_progress(
    step: dict,
    *,
    args: RuntimeNamespace,
    evidence: EvidenceSession,
    step_index: int,
    step_count: int,
    resource_class: str,
) -> None:
    """Emit progress before a sequential policy step enters preflight work."""
    label = str(step.get('label', 'policy-step'))
    evidence.emit(
        f'Policy progress: running {label} ({step_index}/{step_count}); '
        f'mode={args.policy_mode}, resource={resource_class}.'
    )


def policy_step_progress_enabled(step: dict) -> bool:
    """Return whether a step should emit preflight progress evidence."""
    preflight_policy = resolve_policy_runtime_preflight_policy(step)
    return preflight_policy is not None and getattr(preflight_policy, 'checker', None) is not None
