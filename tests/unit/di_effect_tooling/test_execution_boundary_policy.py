"""Tests for execution boundary policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import di_effect_tooling.repo.execution_boundary_policy as execution_boundary_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert Path('justfile') == execution_boundary_policy.JUSTFILE_PATH
    assert 'policy' in execution_boundary_policy.DOCKER_REQUIRED_RECIPES
    assert execution_boundary_policy.DOCKER_GATE_DEFAULT_SERVICE == 'gate-dev'
    assert 'gate-ci' in execution_boundary_policy.DOCKER_GATE_SERVICES
    assert execution_boundary_policy.RECIPE_DOCKER_SERVICE_MAP['ci'] == 'gate-ci'
    assert execution_boundary_policy.UNATTENDED_POLICY_EXPECTED['branch_strategy'] == 'task'


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'execution_boundary.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[paths]',
                'justfile = "./ops/justfile"',
                'pre_commit_hook = "./hooks/pre-commit"',
                'pre_push_hook = "./hooks/pre-push"',
                'ci_pipeline = "./scripts/custom_ci.py"',
                'unattended_git_policy = "./policy/unattended.toml"',
                '',
                '[recipes]',
                'docker_required = ["lint", "ci"]',
                'gate_default_service = "gate-dev"',
                'gate_services = ["gate-dev", "gate-ci"]',
                '',
                '[recipes.service_map]',
                'ci = "gate-ci"',
                '',
                '[markers.pre_commit]',
                'required = ["TOKEN_A"]',
                '',
                '[markers.pre_push]',
                'required = ["TOKEN_B"]',
                '',
                '[markers.ci_pipeline]',
                'required = ["TOKEN_C"]',
                '',
                '[unattended_policy.expected]',
                'branch_strategy = "release"',
                'auto_commit = false',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setenv('DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH', str(policy_path))
    module = importlib.reload(execution_boundary_policy)
    try:
        assert Path('ops/justfile') == module.JUSTFILE_PATH
        assert Path('hooks/pre-commit') == module.PRE_COMMIT_HOOK_PATH
        assert Path('hooks/pre-push') == module.PRE_PUSH_HOOK_PATH
        assert Path('scripts/custom_ci.py') == module.CI_PIPELINE_PATH
        assert Path('policy/unattended.toml') == module.UNATTENDED_GIT_POLICY_PATH
        assert module.DOCKER_REQUIRED_RECIPES == ('lint', 'ci')
        assert module.DOCKER_GATE_DEFAULT_SERVICE == 'gate-dev'
        assert module.DOCKER_GATE_SERVICES == ('gate-dev', 'gate-ci')
        assert module.RECIPE_DOCKER_SERVICE_MAP == {'ci': 'gate-ci'}
        assert module.PRE_COMMIT_REQUIRED_MARKERS == ('TOKEN_A',)
        assert module.PRE_PUSH_REQUIRED_MARKERS == ('TOKEN_B',)
        assert module.CI_PIPELINE_REQUIRED_MARKERS == ('TOKEN_C',)
        assert module.UNATTENDED_POLICY_EXPECTED == {
            'branch_strategy': 'release',
            'auto_commit': False,
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH', raising=False)
        importlib.reload(module)
