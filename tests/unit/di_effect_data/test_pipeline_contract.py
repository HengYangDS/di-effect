"""Contract tests for pipeline validation output."""

from di_effect_data.pipeline import PipelineSpec


def _step_a() -> int:
    return 1


def _step_b() -> int:
    return 2


def test_pipeline_validation_contract(snapshot, step_spec_factory):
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
