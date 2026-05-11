"""Tests for CI pipeline execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.pipeline.execution as execution
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_apply_pipeline_env_overrides_skips_policy_owned_hosted_ci_duplicate() -> None:
    env = execution.apply_pipeline_env_overrides({'PYTHONPATH': 'repo'})
    assert env['PYTHONPATH'] == 'repo'
    assert env[execution.POLICY_SKIP_HOSTED_CI_ENV] == '1'


def test_bind_fast_governance_scope_materializes_and_binds_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}

    monkeypatch.setattr(
        execution,
        'materialize_changed_scope_governance_facts_and_bind_env',
        lambda env, *, root, output_path, working_tree_scope: (
            captured.update(
                {
                    'root': root,
                    'output_path': output_path,
                    'working_tree_scope': working_tree_scope,
                }
            )
            or env.update(
                {
                    'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST': str(output_path),
                    'DI_EFFECT_CHANGED_SCOPE_AUTHORITY': 'governance_facts',
                }
            )
            or ({'schema_version': 1}, str(output_path))
        ),
    )

    env = execution.bind_fast_governance_scope({'PYTHONPATH': 'repo'}, root=tmp_path)

    assert env['PYTHONPATH'] == 'repo'
    assert env['DI_EFFECT_GOVERNANCE_FACTS_MANIFEST'].startswith('var/tmp/ci/pipeline/')
    assert env['DI_EFFECT_CHANGED_SCOPE_AUTHORITY'] == 'governance_facts'
    assert captured['root'] == tmp_path
    assert captured['working_tree_scope'] is True


def test_run_selected_steps_warns_on_optional_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = capture_emit_lines(monkeypatch, execution)

    def _fake_runner(steps: object, **_kwargs: object) -> object:  # noqa: ANN001
        assert steps[0]['name'] == 'docs_opportunity_scan'
        return (
            [
                {
                    'label': 'Running optional advisory step',
                    'required': False,
                    'exit_code': 7,
                    'command': ['python'],
                },
                {
                    'label': 'Running pre-commit',
                    'required': True,
                    'exit_code': 0,
                    'command': ['python'],
                },
            ],
            0,
        )

    monkeypatch.setattr(execution, 'run_labeled_steps_with_records', _fake_runner)

    code = execution.run_selected_steps(
        [
            {
                'name': 'docs_opportunity_scan',
                'label': 'Running optional advisory step',
                'command': ['python'],
                'required': False,
            }
        ],
        env={},
        cwd=Path(),
    )

    assert code == 0
    assert (
        captured[0]
        == 'WARN: Optional step failed: Running optional advisory step (exit code 7); continuing.'
    )


def test_enforce_docker_gate_policy_rejects_host_invocation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(execution.HOOKS_ENV, raising=False)
    monkeypatch.delenv(execution.DOCKER_GATE_MARKER_ENV, raising=False)
    monkeypatch.setattr(execution, 'is_hosted_ci_environment', lambda: False)
    with pytest.raises(RuntimeError, match='Local CI pipeline must run inside Docker gate'):
        execution.enforce_docker_gate_policy()


def test_enforce_docker_gate_policy_allows_docker_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(execution.HOOKS_ENV, raising=False)
    monkeypatch.setenv(execution.DOCKER_GATE_MARKER_ENV, '1')
    monkeypatch.setattr(execution, 'is_hosted_ci_environment', lambda: False)
    execution.enforce_docker_gate_policy()


def test_enforce_docker_gate_policy_allows_break_glass(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(execution.HOOKS_ENV, 'runtime=host')
    monkeypatch.delenv(execution.DOCKER_GATE_MARKER_ENV, raising=False)
    monkeypatch.setattr(execution, 'is_hosted_ci_environment', lambda: False)
    execution.enforce_docker_gate_policy()
