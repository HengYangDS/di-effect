"""Tests for di_effect_data.transforms."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.transforms.execution.runner import run_transforms
from di_effect_data.transforms.step import TransformStep

# ============================================================================
# Tests
# ============================================================================


def test_transform_step_normalizes_and_copies_metadata() -> None:
    metadata = {'stage': 'one'}
    step = TransformStep(name=' step ', transform=lambda x: x + 1, metadata=metadata)
    assert step.name == 'step'
    assert step.metadata == {'stage': 'one'}
    assert step.metadata is not metadata


def test_transform_step_metadata_type_guard() -> None:
    with pytest.raises(TypeError):
        TransformStep(name='step', transform=lambda x: x, metadata=['bad'])


def test_run_transforms_collects_steps() -> None:
    steps = [
        TransformStep(name='add', transform=lambda x: x + 1),
        TransformStep(name='mul', transform=lambda x: x * 2),
    ]
    report = run_transforms(1, steps)
    assert report.output == 4
    assert [step.name for step in report.steps] == ['add', 'mul']
