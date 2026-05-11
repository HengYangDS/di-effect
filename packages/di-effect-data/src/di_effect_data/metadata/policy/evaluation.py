"""Policy semantics validation for metadata.

Responsibility: Assemble policy rules and evaluate metadata semantics by scope.
Usage: Use when evaluating or registering metadata policy rules.
Boundary: No runtime behavior beyond policy-engine assembly and evaluation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.policy.rule import PolicyRule
from di_effect_data.metadata.policy.scopes.pipeline import validate_pipeline_semantics
from di_effect_data.metadata.policy.scopes.step import validate_step_semantics

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_POLICY_ENGINE = cast(PolicyEngine, None)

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
    """Run the pipeline metadata policy rule."""
    return validate_pipeline_semantics(context.data, context.strict)


def _policy_step_rule(context: PolicyContext) -> list:
    """Run the step metadata policy rule."""
    return validate_step_semantics(context.data, context.strict)


# ============================================================================
# Module State
# ============================================================================

globals()['DEFAULT_POLICY_ENGINE'] = PolicyEngine(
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
