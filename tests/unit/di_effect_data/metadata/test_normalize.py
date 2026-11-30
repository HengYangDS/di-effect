"""Tests for metadata value normalization."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_data.metadata.merge import merge_metadata
from di_effect_data.metadata.normalize import normalize_metadata
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Private Helpers
# ============================================================================


def _step() -> Result[Exception, int]:
    """Return one."""
    return Result.success(1)


# ============================================================================
# Tests
# ============================================================================


def test_normalize_metadata_strips_strings_and_drops_blank_values() -> None:
    values = {"owner": " data ", "note": "   ", "retries": 3, "tags": [" a "]}

    normalized = normalize_metadata(values).to_dict()

    assert normalized == {"owner": "data", "retries": 3, "tags": [" a "]}
    assert normalize_metadata(normalized).to_dict() == normalized


def test_specs_normalize_metadata_where_it_enters() -> None:
    step = StepSpec(name="a", fn=_step, metadata={"ownership.team": " data ", "audit.sink": ""})
    spec = PipelineSpec(name="pipe", steps=[step], metadata={"release.version": " 1.0 "})

    assert step.metadata.to_dict() == {"ownership.team": "data"}
    assert spec.metadata.to_dict() == {"release.version": "1.0"}


def test_merge_metadata_normalizes_its_defaults() -> None:
    merged = merge_metadata(None, None, defaults={"resource.queue": " etl ", "audit.sink": " "})

    assert merged.to_dict() == {"resource.queue": "etl"}
