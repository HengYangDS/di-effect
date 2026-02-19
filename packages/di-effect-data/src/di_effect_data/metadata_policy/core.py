"""Policy semantics validation for metadata.

Responsibility: Define policy semantics validation for metadata.
Usage: Use when evaluating or registering rules.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.policy.rule import PolicyRule
from di_effect_data.metadata_policy.pipeline import _validate_pipeline_semantics
from di_effect_data.metadata_policy.steps import _validate_step_semantics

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
    """Internal helper for policy pipeline rule."""
    return _validate_pipeline_semantics(context.data, context.strict)


def _policy_step_rule(context: PolicyContext) -> list:
    """Internal helper for policy step rule."""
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
