"""Tests for policy-run profile runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.policy.profiles.runtime as module
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _profiles() -> dict:
    return {
        'fast-cached': {
            'description': 'Changed-scope policy profile with runtime caches enabled.',
            'evidence_tag': 'fast_cached',
            'policy_mode': 'fast',
            'fast': True,
            'changed_only': True,
            'docs_changed_only': 'true',
            'mypy_changed_only': 'true',
            'ty_changed_only': 'true',
            'cli_changed_only': 'true',
            'mermaid_cache': 'true',
            'env_sets': ['policy-cache-enabled'],
        },
        'kernel-convergence-closure': {
            'description': 'Closure lane.',
            'evidence_tag': 'kernel_convergence_closure',
            'policy_mode': 'full',
            'docs_changed_only': 'false',
            'mypy_changed_only': 'false',
            'ty_changed_only': 'false',
            'cli_changed_only': 'false',
            'mermaid_cache': 'true',
            'env_sets': ['policy-cache-enabled'],
            'env': {
                'DI_EFFECT_PYDOCLINT_CACHE': 'profile-override',
            },
            'steps': [
                {
                    'label': 'Run kernel-convergence close-first regression',
                    'tool_id': 'test.run',
                    'args': [
                        '--kernel-convergence-close-first',
                        '--no-coverage',
                        '--no-report',
                        '--skip-registry-sync',
                    ],
                    'requires': [],
                    'skip_when_no_changed_files': True,
                }
            ],
        },
        'kernel-convergence-closure-uncached': {
            'description': 'Uncached closure lane.',
            'evidence_tag': 'kernel_convergence_closure_uncached',
            'policy_mode': 'full',
            'docs_changed_only': 'false',
            'mypy_changed_only': 'false',
            'ty_changed_only': 'false',
            'cli_changed_only': 'false',
            'mermaid_cache': 'false',
            'force_no_cache': True,
            'env_sets': ['policy-cache-disabled'],
            'steps': [
                {
                    'label': 'Run kernel-convergence close-first regression',
                    'tool_id': 'test.run',
                    'args': [
                        '--kernel-convergence-close-first',
                        '--no-coverage',
                        '--no-report',
                        '--skip-registry-sync',
                    ],
                    'requires': [],
                }
            ],
        },
    }


def _env_sets() -> dict:
    return {
        'policy-cache-enabled': {
            'DI_EFFECT_TEXT_BOUNDARY_CACHE': '1',
            'DI_EFFECT_PYDOCLINT_CACHE': '1',
        },
        'policy-cache-disabled': {
            'DI_EFFECT_TEXT_BOUNDARY_CACHE': '0',
            'DI_EFFECT_PYDOCLINT_CACHE': '0',
            'DI_EFFECT_DOCSTR_COVERAGE_CACHE': '0',
        },
    }


def _args() -> RuntimeNamespace:
    return RuntimeNamespace(
        profile='kernel_convergence_closure',
        evidence_dir=None,
        evidence_tag=None,
        policy_mode=None,
        base=None,
        head=None,
        governance_facts_manifest=None,
        mermaid_config=None,
        fast=False,
        changed_only=False,
        working_tree_scope=False,
        docs_changed_only=None,
        mypy_changed_only=None,
        ty_changed_only=None,
        cli_changed_only=None,
        mermaid_cache=None,
        mermaid_jobs=None,
    )


# ============================================================================
# Tests
# ============================================================================


def test_apply_policy_profile_defaults_uses_normalized_profile_name() -> None:
    args = _args()

    module.apply_policy_profile_defaults(args, _profiles())

    assert args.evidence_tag == 'kernel_convergence_closure'
    assert args.policy_mode == 'full'
    assert args.docs_changed_only is False
    assert args.mypy_changed_only is False
    assert args.ty_changed_only is False
    assert args.cli_changed_only is False
    assert args.mermaid_cache is True


def test_apply_policy_profile_defaults_preserves_explicit_mode_for_cached_fast_profile() -> None:
    args = _args()
    args.profile = 'fast_cached'
    args.policy_mode = 'local'

    module.apply_policy_profile_defaults(args, _profiles())

    assert args.evidence_tag == 'fast_cached'
    assert args.policy_mode == 'local'
    assert args.fast is True
    assert args.changed_only is True
    assert args.docs_changed_only is True
    assert args.mypy_changed_only is True
    assert args.ty_changed_only is True
    assert args.cli_changed_only is True
    assert args.mermaid_cache is True


def test_build_policy_profile_steps_uses_registered_command_plane_tool() -> None:
    steps = module.build_policy_profile_steps('kernel-convergence-closure', _profiles())

    assert steps == [
        {
            'label': 'Run kernel-convergence close-first regression',
            'command': [
                'di-effect',
                'test',
                'run',
                '--kernel-convergence-close-first',
                '--no-coverage',
                '--no-report',
                '--skip-registry-sync',
            ],
            'requires': [],
            'modes': [],
            'skip_when_no_changed_files': True,
        }
    ]


def test_policy_profile_env_returns_profile_process_env_overrides() -> None:
    env = module.policy_profile_env(
        'kernel_convergence_closure_uncached',
        _profiles(),
        _env_sets(),
    )

    assert env == {
        'DI_EFFECT_TEXT_BOUNDARY_CACHE': '0',
        'DI_EFFECT_PYDOCLINT_CACHE': '0',
        'DI_EFFECT_DOCSTR_COVERAGE_CACHE': '0',
    }


def test_policy_profile_env_returns_cached_closure_overrides() -> None:
    env = module.policy_profile_env(
        'kernel_convergence_closure',
        _profiles(),
        _env_sets(),
    )

    assert env == {
        'DI_EFFECT_TEXT_BOUNDARY_CACHE': '1',
        'DI_EFFECT_PYDOCLINT_CACHE': 'profile-override',
    }


def test_policy_profile_env_fails_closed_for_unknown_env_set() -> None:
    with pytest.raises(ValueError, match='Unknown policy env set'):
        module.policy_profile_env('kernel_convergence_closure', _profiles(), {})


def test_apply_policy_profile_step_overrides_forces_explicit_no_cache() -> None:
    steps = [
        {
            'label': 'Check CLI smoke',
            'command': ['di-effect', 'repo', 'check', 'cli', 'smoke', '--cache'],
            'requires': [],
            'modes': [],
        },
        {
            'label': 'Check pydoclint',
            'command': ['di-effect', 'repo', 'check', 'quality', 'pydoclint'],
            'requires': [],
            'modes': [],
        },
    ]

    resolved = module.apply_policy_profile_step_overrides(
        'kernel-convergence-closure-uncached',
        _profiles(),
        steps,
    )

    assert resolved[0]['command'] == [
        'di-effect',
        'repo',
        'check',
        'cli',
        'smoke',
        '--no-cache',
    ]
    assert resolved[1] is steps[1]


def test_unknown_policy_profile_fails_closed() -> None:
    with pytest.raises(ValueError, match='Unknown policy profile'):
        module.build_policy_profile_steps('missing', _profiles())
