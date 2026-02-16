"""Policy semantics validation for metadata."""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_core.policy import PolicyContext
from di_effect_core.policy import PolicyEngine
from di_effect_core.policy import PolicyRule
from di_effect_data.metadata_policy_pipeline import _validate_pipeline_semantics
from di_effect_data.metadata_policy_steps import _validate_step_semantics

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_POLICY_ENGINE',
    'validate_policy_semantics',
]

# ============================================================================
# Public API
# ============================================================================


def validate_policy_semantics(
    metadata: Mapping[str, object],
    *,
    scope: Optional[str],
    strict: bool = False,
    policy_engine: Optional[PolicyEngine] = None,
) -> list:
    """Apply semantic validation rules for policy metadata."""
    if not metadata:
        return []
    engine = policy_engine or DEFAULT_POLICY_ENGINE
    context = PolicyContext(data=metadata, scope=scope, strict=strict)
    return list(engine.evaluate(context))


# ============================================================================
# Private Helpers
# ============================================================================


def _policy_pipeline_rule(context: PolicyContext) -> list:
    return _validate_pipeline_semantics(context.data, context.strict)


def _policy_step_rule(context: PolicyContext) -> list:
    return _validate_step_semantics(context.data, context.strict)


# ============================================================================
# Module State
# ============================================================================

DEFAULT_POLICY_ENGINE = PolicyEngine(
    (
        PolicyRule(
            name='pipeline_semantics',
            scopes=('pipeline',),
            handler=_policy_pipeline_rule,
        ),
        PolicyRule(
            name='step_semantics',
            scopes=('step',),
            handler=_policy_step_rule,
        ),
    )
)
