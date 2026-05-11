"""Tests for package-owned integration CLI entrypoints."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.integration.cli.stack as stack_module
import di_effect_tooling.repo.integration.cli.suite as suite_module
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Test Data
# ============================================================================

RUN_CASES = (
    (
        suite_module,
        {
            'env_file': '.config/env/integration/.env.local',
            'compose_file': 'tools/autonomy/docker-compose.integration.yml',
            'profile': 'heavy',
            'parallel_limit': '2',
            'no_docker': True,
            'wait_timeout': 30,
            'pytest_args': ['tests/integration/test_connectors_integration.py'],
            'evidence_dir': 'var/evidence/integration-suite',
            'evidence_tag': 'smoke',
        },
        {
            'env_file': '.config/env/integration/.env.local',
            'compose_file': 'tools/autonomy/docker-compose.integration.yml',
            'profile': 'heavy',
            'parallel_limit': '2',
            'no_docker': True,
            'wait_timeout': 30,
            'pytest_args': ['tests/integration/test_connectors_integration.py'],
            'evidence_dir': 'var/evidence/integration-suite',
            'evidence_tag': 'smoke',
        },
        'integration_suite.run',
    ),
    (
        stack_module,
        {
            'action': 'up',
            'env_file': '.config/env/integration/.env.local',
            'compose_file': 'tools/autonomy/docker-compose.integration.yml',
            'profile': 'heavy',
            'parallel_limit': '2',
            'tail': '100',
            'auto_down': True,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        {
            'action': 'up',
            'env_file': '.config/env/integration/.env.local',
            'compose_file': 'tools/autonomy/docker-compose.integration.yml',
            'profile': 'heavy',
            'parallel_limit': '2',
            'tail': '100',
            'auto_down': True,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        'integration_stack.run',
    ),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields', 'dispatch_attr'), RUN_CASES)
def test_command_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    run_kwargs: dict,
    expected_fields: dict,
    dispatch_attr: str,
) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        run_kwargs=run_kwargs,
        expected_fields=expected_fields,
        dispatch_attr=dispatch_attr,
    )


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields', 'dispatch_attr'), RUN_CASES)
def test_command_passes_explicit_runtime_runner(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    run_kwargs: dict,
    expected_fields: dict,
    dispatch_attr: str,
) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        run_kwargs=run_kwargs,
        expected_fields=expected_fields,
        runner_attr=dispatch_attr,
    )


@pytest.mark.parametrize('module', [stack_module, suite_module])
def test_main_delegates_to_single_command_runner(
    monkeypatch: pytest.MonkeyPatch, module: object
) -> None:
    monkeypatch.setattr(module, '_run_command', lambda **kwargs: 9)
    assert module.main() == 9
