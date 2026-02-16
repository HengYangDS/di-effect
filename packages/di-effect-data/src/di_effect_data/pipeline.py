"""Pipeline DSL facade."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_data import pipeline_schedule
from di_effect_data import pipeline_spec_helpers
from di_effect_data.pipeline_builder import PipelineBuilder
from di_effect_data.pipeline_plan import DEFAULT_PIPELINE_COMPILER
from di_effect_data.pipeline_plan import DEFAULT_PIPELINE_RUNNER
from di_effect_data.pipeline_plan import PipelineCompiler
from di_effect_data.pipeline_plan import PipelinePlan
from di_effect_data.pipeline_plan import PipelineRunner
from di_effect_data.pipeline_plan import compile_pipeline
from di_effect_data.pipeline_plan import export_mermaid
from di_effect_data.pipeline_plan import run_pipeline_locally
from di_effect_data.pipeline_plan import validate_spec
from di_effect_data.pipeline_spec import PipelineSpec
from di_effect_data.pipeline_spec import StepSpec
from di_effect_data.pipeline_steps import dolphindb_step
from di_effect_data.pipeline_steps import extract_step
from di_effect_data.pipeline_steps import load_step
from di_effect_data.pipeline_steps import pipeline
from di_effect_data.pipeline_steps import sql_step
from di_effect_data.pipeline_steps import step

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PipelineBuilder',
    'PipelineCompiler',
    'PipelinePlan',
    'PipelineRunner',
    'PipelineSpec',
    'StepSpec',
    'compile_pipeline',
    'DEFAULT_PIPELINE_COMPILER',
    'DEFAULT_PIPELINE_RUNNER',
    'dolphindb_step',
    'export_mermaid',
    'extract_step',
    'load_step',
    'run_pipeline_locally',
    'sql_step',
    'validate_spec',
    'pipeline',
    'step',
]

# ============================================================================
# Types and Constants
# ============================================================================

_CRONITER = pipeline_spec_helpers._CRONITER

# ============================================================================
# Private Helpers
# ============================================================================


def _noop_step() -> None:
    return None


def _infer_schedule_granularity(schedule: str) -> Optional[str]:
    return pipeline_schedule._infer_schedule_granularity(
        schedule,
        croniter_optional=_CRONITER,
    )


def _infer_schedule_granularity_with_croniter(schedule: str) -> Optional[str]:
    return pipeline_schedule._infer_schedule_granularity_with_croniter(
        schedule,
        croniter_optional=_CRONITER,
    )


def _infer_schedule_granularity_from_fields(value: str) -> Optional[str]:
    return pipeline_schedule._infer_schedule_granularity_from_fields(value)


def _granularity_from_seconds(seconds: float) -> Optional[str]:
    return pipeline_schedule._granularity_from_seconds(seconds)
