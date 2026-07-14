"""Tests for the CI pipeline control runtime."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.pipeline.control as module
from tests._factories import default_args
from tests._tooling_output_capture import capture_emit_lines

# ============================================================================
# Test Data
# ============================================================================

_CI_PIPELINE_ARG_DEFAULTS = {
    'mode': 'full',
    'check_hosted_templates': False,
    'auto_optimize_docs': False,
    'auto_fix_cross_platform': False,
    'auto_scan_refactor_opportunities': False,
    'auto_sync_refactor_tasks': False,
    'auto_scan_skill_opportunities': False,
    'auto_sync_skill_tasks': False,
    'hosted_templates_require_present': False,
    'skip_template_check': False,
    'skip_docs_opportunity_scan': False,
    'skip_cross_platform_autofix': False,
    'skip_refactor_opportunity_scan': False,
    'skip_refactor_task_sync': False,
    'skip_skill_opportunity_scan': False,
    'skip_skill_task_sync': False,
    'skip_hosted_ci_lint': False,
    'skip_pre_commit': False,
    'skip_policy': False,
    'skip_tests': False,
    'offline': False,
}

# ============================================================================
# Tests
# ============================================================================


def test_run_rejects_invalid_mode() -> None:
    with pytest.raises(ValueError, match='Invalid --mode'):
        module.run(default_args(_CI_PIPELINE_ARG_DEFAULTS, mode='bogus'))


def test_run_stops_before_hook_execution_when_offline_cache_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Offline mode emits one structured cache miss and never invokes hooks."""
    captured = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(module, 'validate_options', lambda _args: None)
    monkeypatch.setattr(module, 'enforce_docker_gate_policy', lambda: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'offline_cache_preflight',
        lambda _config_path: {
            'kind': 'offline_pre_commit_cache_preflight',
            'state': 'offline_precommit_cache_missing',
            'blocking': True,
            'missing': [
                {
                    'repo': 'https://github.com/example/hooks',
                    'rev': 'v1.2.3',
                    'additional_dependencies': [],
                }
            ],
        },
    )
    monkeypatch.setattr(
        module,
        'run_selected_steps',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('offline cache misses must stop before pre-commit execution')
        ),
    )

    code = module.run(default_args(_CI_PIPELINE_ARG_DEFAULTS, offline=True))

    assert code == 2
    assert json.loads(captured[0])['state'] == 'offline_precommit_cache_missing'


def test_run_restricts_git_protocol_after_offline_cache_admission(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A cache-ready offline lane preserves stages but disallows remote Git protocols."""
    captured: dict[str, object] = {}
    monkeypatch.setattr(module, 'validate_options', lambda _args: None)
    monkeypatch.setattr(module, 'enforce_docker_gate_policy', lambda: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'offline_cache_preflight',
        lambda _config_path: {'blocking': False, 'state': 'ready'},
    )
    monkeypatch.setattr(module, 'apply_pythonpath', lambda *, root: {'PYTHONPATH': str(root)})
    monkeypatch.setattr(module, 'apply_pipeline_env_overrides', dict)
    monkeypatch.setattr(module, 'build_steps', lambda *_args, **_kwargs: [{'name': 'pre_commit'}])
    monkeypatch.setattr(module, 'select_steps', lambda steps, **_kwargs: list(steps))
    monkeypatch.setattr(
        module,
        'run_selected_steps',
        lambda _steps, *, env, cwd: captured.update({'env': env, 'cwd': cwd}) or 0,
    )

    code = module.run(default_args(_CI_PIPELINE_ARG_DEFAULTS, offline=True))

    assert code == 0
    assert captured['env']['GIT_ALLOW_PROTOCOL'] == 'file'
    assert captured['cwd'] == tmp_path


def test_command_help_excludes_retired_gitlab_ci_lint_skip_alias(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert module.main(['run', '--help']) == 0

    retired_flag = '--skip-' + 'gitlab-ci-lint'
    assert retired_flag not in capsys.readouterr().out


def test_command_rejects_retired_gitlab_ci_lint_skip_alias() -> None:
    retired_flag = '--skip-' + 'gitlab-ci-lint'

    with pytest.raises(Exception) as exc_info:  # noqa: BLE001
        module.main(['run', retired_flag])

    assert retired_flag in str(exc_info.value)


def test_run_returns_zero_when_no_steps_selected(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(module, 'validate_options', lambda _args: None)
    monkeypatch.setattr(module, 'enforce_docker_gate_policy', lambda: None)
    monkeypatch.setattr(module, 'build_steps', lambda *_args, **_kwargs: ['raw'])
    monkeypatch.setattr(module, 'select_steps', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    code = module.run(default_args(_CI_PIPELINE_ARG_DEFAULTS))

    assert code == 0
    assert captured == ['No CI stages selected.']


def test_run_executes_selected_steps_with_env_overrides(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(
        module, 'validate_options', lambda _args: captured.setdefault('validated', True)
    )
    monkeypatch.setattr(
        module, 'enforce_docker_gate_policy', lambda: captured.setdefault('enforced', True)
    )

    def _fake_build_steps(*_args: object, **kwargs: object) -> object:
        captured['build_manifest'] = kwargs.get('governance_facts_manifest')
        return [{'name': 'policy'}]

    monkeypatch.setattr(module, 'build_steps', _fake_build_steps)
    monkeypatch.setattr(module, 'select_steps', lambda steps, **_kwargs: list(steps))
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda *, root: {'PYTHONPATH': str(root)})
    monkeypatch.setattr(
        module,
        'apply_pipeline_env_overrides',
        lambda env: {'PYTHONPATH': env['PYTHONPATH'], 'DI_EFFECT_RESOURCE_STRICT': '1'},
    )
    monkeypatch.setattr(
        module,
        'bind_fast_governance_scope',
        lambda env, *, root: {
            **env,
            'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST': 'var/tmp/ci/pipeline/governance.json',
            'DI_EFFECT_CHANGED_SCOPE_AUTHORITY': 'governance_facts',
            'BOUND_ROOT': str(root),
        },
    )
    monkeypatch.setattr(
        module,
        'run_selected_steps',
        lambda steps, *, env, cwd: captured.update({'steps': steps, 'env': env, 'cwd': cwd}) or 19,
    )

    code = module.run(default_args(_CI_PIPELINE_ARG_DEFAULTS, mode='fast', skip_tests=True))

    assert code == 19
    assert captured['validated'] is True
    assert captured['enforced'] is True
    assert captured['steps'] == [{'name': 'policy'}]
    assert captured['env']['DI_EFFECT_RESOURCE_STRICT'] == '1'
    assert captured['env']['DI_EFFECT_GOVERNANCE_FACTS_MANIFEST'] == (
        'var/tmp/ci/pipeline/governance.json'
    )
    assert captured['build_manifest'] == 'var/tmp/ci/pipeline/governance.json'
    assert captured['env']['DI_EFFECT_CHANGED_SCOPE_AUTHORITY'] == 'governance_facts'
    assert captured['env']['BOUND_ROOT'] == str(tmp_path)
    assert captured['cwd'] == tmp_path


def test_run_skips_fast_governance_binding_when_changed_only_steps_are_absent(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'validate_options', lambda _args: None)
    monkeypatch.setattr(module, 'enforce_docker_gate_policy', lambda: None)
    monkeypatch.setattr(
        module, 'build_steps', lambda *_args, **_kwargs: [{'name': 'semantic_gate'}]
    )
    monkeypatch.setattr(module, 'select_steps', lambda steps, **_kwargs: list(steps))
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda *, root: {'PYTHONPATH': str(root)})
    monkeypatch.setattr(module, 'apply_pipeline_env_overrides', dict)
    monkeypatch.setattr(
        module,
        'bind_fast_governance_scope',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('bind_fast_governance_scope must not run without policy/tests steps')
        ),
    )
    monkeypatch.setattr(
        module,
        'run_selected_steps',
        lambda steps, *, env, cwd: captured.update({'steps': steps, 'env': env, 'cwd': cwd}) or 0,
    )

    code = module.run(
        default_args(_CI_PIPELINE_ARG_DEFAULTS, mode='fast', skip_policy=True, skip_tests=True)
    )

    assert code == 0
    assert captured['steps'] == [{'name': 'semantic_gate'}]
    assert captured['env'] == {'PYTHONPATH': str(tmp_path)}
    assert captured['cwd'] == tmp_path
