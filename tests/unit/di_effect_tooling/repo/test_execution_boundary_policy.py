"""Tests for execution boundary policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.policy.loading as execution_boundary_policy
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
from tests._factories import repository_root
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert Path('justfile') == execution_boundary_policy.JUSTFILE_PATH
    assert (
        Path('.config/tooling/control_plane/git.toml') == execution_boundary_policy.GIT_POLICY_PATH
    )
    assert execution_boundary_policy.PRE_COMMIT_HOOK_PATH in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
    assert execution_boundary_policy.PRE_PUSH_HOOK_PATH in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
    assert 'policy' in execution_boundary_policy.DOCKER_REQUIRED_RECIPES
    assert execution_boundary_policy.DOCKER_GATE_DEFAULT_SERVICE == 'gate-dev'
    assert 'gate-ci' in execution_boundary_policy.DOCKER_GATE_SERVICES
    assert execution_boundary_policy.RECIPE_DOCKER_SERVICE_MAP['ci'] == 'gate-ci'
    assert execution_boundary_policy.PRE_COMMIT_HOST_SAFE_STEPS == ('skill_activation_routing',)
    assert execution_boundary_policy.PRE_PUSH_HOST_SAFE_STEPS == (
        'collaboration_hardening_check',
        'policy_fast_changed_only',
        'policy_full_triggered',
        'changed_tests_fast',
        'hosted_ci_template_sync_check',
    )
    assert execution_boundary_policy.UNATTENDED_POLICY_EXPECTED['branch_strategy'] == 'task'
    assert (
        execution_boundary_policy.INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND
        == 'di-effect control-plane check skill-activation --working-tree-scope'
    )
    assert execution_boundary_policy.COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS == (
        'branch_strategy',
        'auto_include_unrelated',
        'auto_include_untracked',
        'auto_commit',
        'auto_push',
        'protect_shared_worktree_branch_switch',
        'push_cooldown_seconds',
    )
    assert execution_boundary_policy.COLLABORATION_PROFILE_SHARED_EXPECTED == {
        'protect_shared_worktree_branch_switch': True,
    }


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'execution_boundary.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[paths]',
                'justfile = "./ops/justfile"',
                'pre_commit_hook = "./hooks/pre-commit"',
                'pre_push_hook = "./hooks/pre-push"',
                'ci_pipeline = "./packages/di-effect-tooling/src/di_effect_tooling/repo/commands/custom_ci.py"',
                'git_policy = "./policy/git.toml"',
                'unattended_git_policy = "./policy/unattended.toml"',
                'interactive_profile = "./profiles/interactive.toml"',
                'unattended_profile = "./profiles/unattended.toml"',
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
                '[hooks.pre_commit]',
                'host_safe_steps = ["skill_activation_routing"]',
                '',
                '[hooks.pre_push]',
                'host_safe_steps = ["skill_activation_routing", "hosted_ci_template_sync_check"]',
                '',
                '[unattended_policy.expected]',
                'branch_strategy = "release"',
                'auto_commit = false',
                '',
                '[collaboration_profiles]',
                'interactive_pre_commit_command = "python -m demo.interactive"',
                'unattended_pre_commit_command = "python -m demo.unattended"',
                'unattended_alignment_keys = ["branch_strategy", "auto_commit"]',
                '',
                '[collaboration_profiles.shared_expected]',
                'protect_shared_worktree_branch_switch = true',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH', str(policy_path))
    module = importlib.reload(execution_boundary_policy)
    try:
        assert Path('ops/justfile') == module.JUSTFILE_PATH
        assert Path('hooks/pre-commit') == module.PRE_COMMIT_HOOK_PATH
        assert Path('hooks/pre-push') == module.PRE_PUSH_HOOK_PATH
        assert (
            Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/custom_ci.py')
            == module.CI_PIPELINE_PATH
        )
        assert Path('policy/git.toml') == module.GIT_POLICY_PATH
        assert Path('policy/unattended.toml') == module.UNATTENDED_GIT_POLICY_PATH
        assert Path('profiles/interactive.toml') == module.INTERACTIVE_PROFILE_PATH
        assert Path('profiles/unattended.toml') == module.UNATTENDED_PROFILE_PATH
        assert module.DOCKER_REQUIRED_RECIPES == ('lint', 'ci')
        assert module.DOCKER_GATE_DEFAULT_SERVICE == 'gate-dev'
        assert module.DOCKER_GATE_SERVICES == ('gate-dev', 'gate-ci')
        assert module.RECIPE_DOCKER_SERVICE_MAP == {'ci': 'gate-ci'}
        assert module.PRE_COMMIT_HOST_SAFE_STEPS == ('skill_activation_routing',)
        assert module.PRE_PUSH_HOST_SAFE_STEPS == (
            'skill_activation_routing',
            'hosted_ci_template_sync_check',
        )
        assert module.PRE_COMMIT_REQUIRED_MARKERS == ('TOKEN_A',)
        assert module.PRE_PUSH_REQUIRED_MARKERS == ('TOKEN_B',)
        assert module.CI_PIPELINE_REQUIRED_MARKERS == ('TOKEN_C',)
        assert module.UNATTENDED_POLICY_EXPECTED == {
            'branch_strategy': 'release',
            'auto_commit': False,
        }
        assert (
            module.INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND == 'python -m demo.interactive'
        )
        assert module.UNATTENDED_PROFILE_REQUIRED_PRE_COMMIT_COMMAND == 'python -m demo.unattended'
        assert module.COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS == (
            'branch_strategy',
            'auto_commit',
        )
        assert module.COLLABORATION_PROFILE_SHARED_EXPECTED == {
            'protect_shared_worktree_branch_switch': True,
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_apply_payload_defaults_missing_hooks_to_empty_tuples() -> None:
    module = execution_boundary_policy
    try:
        module._apply_payload(  # noqa: SLF001
            {
                'paths': {
                    'justfile': './justfile',
                    'pre_commit_hook': f'./{execution_boundary_policy.PRE_COMMIT_HOOK_PATH.as_posix()}',
                    'pre_push_hook': f'./{execution_boundary_policy.PRE_PUSH_HOOK_PATH.as_posix()}',
                    'ci_pipeline': './packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py',
                    'git_policy': './.config/tooling/control_plane/git.toml',
                    'unattended_git_policy': './.config/tooling/control_plane/git.unattended.toml',
                    'interactive_profile': './.config/tooling/control_plane/profiles/interactive.toml',
                    'unattended_profile': './.config/tooling/control_plane/profiles/unattended.toml',
                },
                'recipes': {
                    'docker_required': ['lint'],
                    'gate_default_service': 'gate-dev',
                    'gate_services': ['gate-dev'],
                    'service_map': {},
                },
                'markers': {
                    'pre_commit': {'required': ['TOKEN_A']},
                    'pre_push': {'required': ['TOKEN_B']},
                    'ci_pipeline': {'required': ['TOKEN_C']},
                },
                'unattended_policy': {'expected': {'branch_strategy': 'task'}},
                'collaboration_profiles': {
                    'interactive_pre_commit_command': 'python -m demo.interactive',
                    'unattended_pre_commit_command': 'python -m demo.unattended',
                    'unattended_alignment_keys': ['branch_strategy'],
                    'shared_expected': {'protect_shared_worktree_branch_switch': True},
                },
            }
        )

        assert module.PRE_COMMIT_HOST_SAFE_STEPS == ()
        assert module.PRE_PUSH_HOST_SAFE_STEPS == ()
    finally:
        importlib.reload(module)


def test_commit_msg_hook_uses_canonical_control_plane_git_policy_path() -> None:
    root = repository_root()
    text = (root / '.githooks' / '_commit_msg' / 'entrypoint.py').read_text(encoding='utf-8')

    assert ".config' / 'tooling' / 'control_plane' / 'git.toml'" in text
    assert ".config' / 'tooling' / 'agents' / 'git.toml'" not in text
