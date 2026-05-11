"""Tests for policy execution scheduling controls."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_stdlib.runtime.parallel as parallel_runtime
import di_effect_tooling.repo.policy.model.step_identity.repo.layout as layout_step_ids
import di_effect_tooling.repo.policy.runtime.execution.control as module

# ============================================================================
# Tests
# ============================================================================


def _set_cpu_count(monkeypatch: pytest.MonkeyPatch, value: int) -> None:
    monkeypatch.setattr(parallel_runtime.os, 'cpu_count', lambda: value)
    monkeypatch.setattr(parallel_runtime.os, 'sched_getaffinity', None, raising=False)


def test_parallel_workers_auto_scales_by_mode_cpu_and_resource(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_cpu_count(monkeypatch, 10)

    assert module._parallel_workers('full', 20, 'standard', {}) == 9  # noqa: SLF001
    assert module._parallel_workers('full', 20, 'heavy', {}) == 3  # noqa: SLF001
    assert module._parallel_workers('fast', 20, 'standard', {}) == 9  # noqa: SLF001


def test_parallel_workers_respect_profile_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_cpu_count(monkeypatch, 10)

    assert (
        module._parallel_workers(  # noqa: SLF001
            'full',
            20,
            'standard',
            {'DI_EFFECT_POLICY_PARALLEL_FULL_WORKERS': '2'},
        )
        == 2
    )


def test_parallel_workers_respect_dynamic_env_caps(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_cpu_count(monkeypatch, 24)

    assert (
        module._parallel_workers(  # noqa: SLF001
            'full',
            40,
            'standard',
            {'DI_EFFECT_POLICY_PARALLEL_FULL_CAP': '12'},
        )
        == 12
    )
    assert (
        module._parallel_workers(  # noqa: SLF001
            'full',
            40,
            'heavy',
            {'DI_EFFECT_POLICY_PARALLEL_HEAVY_CAP': '4'},
        )
        == 4
    )


def test_parallel_worker_decision_explains_auto_scaling(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_cpu_count(monkeypatch, 24)

    decision = module._parallel_worker_decision(  # noqa: SLF001
        'full',
        40,
        'standard',
        {'DI_EFFECT_POLICY_PARALLEL_FULL_CAP': '12'},
    )

    assert decision == {
        'workers': 12,
        'source': 'auto',
        'task_count': 40,
        'resource': 'standard',
        'cpu_count': 24,
        'desired_workers': 23,
        'mode_cap': 12,
        'resource_cap': 23,
        'effective_cap': 12,
    }


def test_parallel_worker_decision_explains_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_cpu_count(monkeypatch, 24)

    decision = module._parallel_worker_decision(  # noqa: SLF001
        'full',
        40,
        'standard',
        {'DI_EFFECT_POLICY_PARALLEL_FULL_WORKERS': '5'},
    )

    assert decision == {
        'workers': 5,
        'source': 'override:DI_EFFECT_POLICY_PARALLEL_FULL_WORKERS',
        'task_count': 40,
        'resource': 'standard',
        'cpu_count': 24,
        'desired_workers': 5,
        'mode_cap': 5,
        'resource_cap': 5,
        'effective_cap': 5,
    }


def test_parallel_workers_respect_cpu_affinity_when_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(parallel_runtime.os, 'cpu_count', lambda: 64)
    monkeypatch.setattr(
        parallel_runtime.os,
        'sched_getaffinity',
        lambda _pid: set(range(6)),
        raising=False,
    )

    assert module._parallel_workers('full', 20, 'standard', {}) == 5  # noqa: SLF001


def test_parallel_resource_uses_declared_runtime_step_policy() -> None:
    assert (
        module._parallel_resource_class(  # noqa: SLF001
            {'step_id': layout_step_ids.STEP_ID_MODULE_LAYOUT}
        )
        == 'heavy'
    )
