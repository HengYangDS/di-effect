"""Tests that every validating surface reads the registry's declared strictness default."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path

import attrs
import pytest

from di_effect_core.result.base import Result
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.execution.runner import PipelineIORunner
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_data.metadata.validation.issue_levels import LEVEL_WARNING
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.plan.runner import run_pipeline_locally
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Test Data
# ============================================================================

_STRICT_REGISTRY: MetadataRegistry = attrs.evolve(DEFAULT_METADATA_REGISTRY, strict=True)
_UNKNOWN_KEY = {"unknown.key": 1}

# ============================================================================
# Private Helpers
# ============================================================================


def _step() -> Result[Exception, int]:
    """Return one."""
    return Result.success(1)


def _spec() -> PipelineSpec:
    return PipelineSpec(name="pipe", steps=[StepSpec(name="a", fn=_step)], metadata=_UNKNOWN_KEY)


def _run_with_io(spec: PipelineSpec, **kwargs: object) -> object:
    return run_pipeline_with_io(spec, IOManager(), **kwargs)  # ty: ignore[invalid-argument-type]


def _run_with_runner(spec: PipelineSpec, **kwargs: object) -> object:
    return PipelineIORunner(IOManager()).run(spec, **kwargs)  # ty: ignore[invalid-argument-type]


def _run_locally(spec: PipelineSpec, **kwargs: object) -> object:
    return run_pipeline_locally(spec, **kwargs)  # ty: ignore[invalid-argument-type]


def _compile(spec: PipelineSpec, **kwargs: object) -> object:
    return compile_pipeline(spec, **kwargs)  # ty: ignore[invalid-argument-type]


def _assert_valid(spec: PipelineSpec, **kwargs: object) -> object:
    return spec.assert_valid(**kwargs)  # ty: ignore[invalid-argument-type]


# ============================================================================
# Tests
# ============================================================================


def test_validating_surfaces_read_the_declared_default() -> None:
    spec = _spec()

    assert [issue.level for issue in spec.validate()] == [LEVEL_WARNING]
    assert [issue.level for issue in spec.validate(registry=_STRICT_REGISTRY)] == [LEVEL_ERROR]
    assert [issue.level for issue in _STRICT_REGISTRY.validate(_UNKNOWN_KEY)] == [LEVEL_ERROR]
    overridden = spec.validate(registry=_STRICT_REGISTRY, strict=False)
    assert [issue.level for issue in overridden] == [LEVEL_WARNING]


@pytest.mark.parametrize(
    "surface", [_assert_valid, _compile, _run_locally, _run_with_io, _run_with_runner]
)
def test_running_surfaces_read_the_declared_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, surface: Callable[..., object]
) -> None:
    monkeypatch.setenv("DI_EFFECT_IR_CAS_ROOT", str(tmp_path))
    spec = _spec()

    surface(spec)
    surface(spec, registry=_STRICT_REGISTRY, strict=False)
    with pytest.raises(ValueError, match="metadata key not registered"):
        surface(spec, registry=_STRICT_REGISTRY)
