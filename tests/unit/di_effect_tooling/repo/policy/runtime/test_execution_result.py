"""Tests for canonical policy step Result semantics."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.policy.runtime.execution.result.construction as result_construction
import di_effect_tooling.repo.policy.runtime.execution.result.events as result_events
import di_effect_tooling.repo.policy.runtime.execution.result.projection as result_projection
import di_effect_tooling.repo.policy.runtime.step_policy.preflight as step_policy_preflight
import di_effect_tooling.repo.policy.runtime.step_policy.result as step_policy_result

# ============================================================================
# Private Helpers
# ============================================================================


class _HooksRecorder:
    def __init__(self) -> None:
        self.events = []

    def has_listeners(self) -> bool:
        return True

    def emit_event(self, event: object) -> None:
        self.events.append(event)


# ============================================================================
# Tests
# ============================================================================


def test_build_policy_step_result_uses_declared_result_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        result_construction,
        'resolve_policy_runtime_result_contract',
        lambda _step: step_policy_result.PolicyRuntimeResultContract(
            success_outcome='demo.ok',
            failure_outcome='demo.fail',
            reprobe_resolved_outcome='demo.reprobe',
        ),
    )

    success = result_construction.build_policy_step_result(
        {'label': 'Demo success', 'step_id': 'demo.step'},
        seconds=0.25,
        exit_code=0,
    )
    failure = result_construction.build_policy_step_result(
        {'label': 'Demo failure', 'step_id': 'demo.step'},
        seconds=0.5,
        exit_code=7,
    )
    reprobe = result_construction.build_policy_step_reprobe_resolved_result(
        {'label': 'Demo reprobe', 'step_id': 'demo.step'},
        seconds=0.75,
    )

    assert success.unwrap().outcome == 'demo.ok'
    assert failure.error.outcome == 'demo.fail'
    assert reprobe.unwrap().outcome == 'demo.reprobe'
    assert reprobe.unwrap().reprobe_state == 'resolved'


def test_build_policy_step_preflight_cache_hit_result_uses_declared_cache_outcome(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        result_construction,
        'resolve_policy_runtime_preflight_policy',
        lambda _step: step_policy_preflight.PolicyRuntimePreflightPolicy(
            success_outcome='demo.cache_hit'
        ),
    )

    result = result_construction.build_policy_step_preflight_cache_hit_result(
        {'label': 'Demo cache', 'step_id': 'demo.cache'},
        seconds=0.1,
    )

    assert result_projection.policy_step_result_row(result) == {
        'label': 'Demo cache',
        'step_id': 'demo.cache',
        'seconds': 0.1,
        'exit_code': 0,
        'outcome': 'demo.cache_hit',
        'cached': True,
        'reprobe_state': 'not_requested',
    }


def test_emit_policy_step_result_emits_canonical_hook_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    hooks = _HooksRecorder()
    monkeypatch.setattr(result_events, 'get_global_hooks', lambda: hooks)

    result = result_construction.build_policy_step_result(
        {'label': 'Demo event', 'step_id': 'demo.event'},
        seconds=1.5,
        exit_code=0,
    )
    returned = result_events.emit_policy_step_result(result, owner='execution')

    assert returned is result
    assert len(hooks.events) == 1
    event = hooks.events[0]
    assert event.name == 'tooling.policy.step.evaluated'
    assert event.context['lane'] == 'repo.policy.runtime'
    assert event.context['owner'] == 'execution'
    assert event.payload == {
        'label': 'Demo event',
        'step_id': 'demo.event',
        'seconds': 1.5,
        'exit_code': 0,
        'outcome': 'executed',
        'cached': False,
        'reprobe_state': 'not_requested',
        'ok': True,
    }
