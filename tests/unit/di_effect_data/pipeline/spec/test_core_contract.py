"""Contract tests for pipeline validation output."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Private Helpers
# ============================================================================


def _step_a() -> Result[Exception, int]:
    """Return step a."""
    return Result.success(1)


def _step_b() -> Result[Exception, int]:
    """Return step b."""
    return Result.success(2)


# ============================================================================
# Tests
# ============================================================================


def test_pipeline_validation_contract(snapshot: object, step_spec_factory: object) -> None:
    step_a = step_spec_factory(name='a', fn=_step_a)
    step_b = step_spec_factory(name='a', fn=_step_b)
    spec = PipelineSpec(
        name='contract',
        steps=[step_a, step_b],
        edges=[('a', 'missing')],
        metadata={'run.context.required': True},
    )
    issues = spec.validate(strict=False)
    snapshot([issue.to_dict() for issue in issues], name='pipeline_validation_contract')
