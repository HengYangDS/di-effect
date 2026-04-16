"""Tests for .githooks/pre-push helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os
import subprocess
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

from di_effect_compat.contextlib import nullcontext
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Helpers
# ============================================================================


def _load_pre_push_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    script_path = hooks_dir / 'pre-push'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('pre_push_hook', str(script_path))
        spec = importlib.util.spec_from_loader('pre_push_hook', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load pre-push hook at {script_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


pre_push_hook = _load_pre_push_module()


def _write_namespace_module(root: Path, relative_path: str, content: str) -> None:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_run_primary_worktree_guard_runs_branch_guard_before_mutation_guard(
    monkeypatch, tmp_path: Path
):
    calls = []

    monkeypatch.setattr(
        pre_push_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: calls.append('branch') or 0,
    )
    monkeypatch.setattr(
        pre_push_hook,
        '_shared_run_primary_worktree_mutation_guard',
        lambda **_kwargs: calls.append('mutation') or 0,
    )

    code = pre_push_hook._run_primary_worktree_guard(tmp_path)  # noqa: SLF001

    assert code == 0
    assert calls == ['branch', 'mutation']


def test_run_primary_worktree_guard_short_circuits_on_branch_guard_failure(
    monkeypatch, tmp_path: Path
):
    calls = []

    monkeypatch.setattr(
        pre_push_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: calls.append('branch') or 5,
    )
    monkeypatch.setattr(
        pre_push_hook,
        '_shared_run_primary_worktree_mutation_guard',
        lambda **_kwargs: calls.append('mutation') or 0,
    )

    code = pre_push_hook._run_primary_worktree_guard(tmp_path)  # noqa: SLF001

    assert code == 5
    assert calls == ['branch']


def test_run_primary_worktree_guard_returns_mutation_guard_failure(monkeypatch, tmp_path: Path):
    calls = []

    monkeypatch.setattr(
        pre_push_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: calls.append('branch') or 0,
    )
    monkeypatch.setattr(
        pre_push_hook,
        '_shared_run_primary_worktree_mutation_guard',
        lambda **_kwargs: calls.append('mutation') or 9,
    )

    code = pre_push_hook._run_primary_worktree_guard(tmp_path)  # noqa: SLF001

    assert code == 9
    assert calls == ['branch', 'mutation']


def test_resolve_docker_python_prefers_cached_candidate(monkeypatch, tmp_path: Path):
    seen = []

    def _fake_capture(_root, command):  # noqa: ANN001
        seen.append(list(command))
        return (0, 'Python 3.12.0', '')

    monkeypatch.setattr(pre_push_hook, '_run_in_docker_gate_capture', _fake_capture)
    pre_push_hook._store_cached_docker_python(tmp_path, 'python3')  # noqa: SLF001

    resolved = pre_push_hook._resolve_docker_python(tmp_path)  # noqa: SLF001

    assert resolved == 'python3'
    assert seen[0] == ['python3', '--version']


def test_pre_push_bootstraps_current_worktree_python_paths_before_imports(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[3]
    fake_src = tmp_path / 'shadow-src'
    _write_namespace_module(
        fake_src,
        'di_effect_tooling/repo/branch_promotion/policy.py',
        '\n'.join(
            [
                'BRANCH_PROMOTION_INTEGRATION_BRANCHES = ()',
                'BRANCH_PROMOTION_RELEASE_BRANCHES = ()',
                "BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX = 'submit/'",
                '',
                'def normalize_branch_name(value):',
                "    return str(value or '').strip()",
                '',
            ]
        ),
    )
    env = dict(os.environ)
    env['DI_EFFECT_SKIP_PRE_PUSH'] = '1'
    env['PYTHONPATH'] = str(fake_src)

    result = subprocess.run(
        [sys.executable, str(root / '.githooks' / 'pre-push')],
        cwd=str(root),
        env=env,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )

    assert result.returncode == 0
    assert 'pre-push skipped via DI_EFFECT_SKIP_PRE_PUSH=1' in result.stdout
    assert 'ImportError' not in result.stderr


def test_build_pre_push_steps_routes_strict_mode_to_direct_host_safe_proof_steps():
    steps = pre_push_hook._build_pre_push_steps(  # noqa: SLF001
        strict_mode=True,
        run_hardening=True,
        template_checks_required=True,
        docker_python='python',
    )

    step_map = {step['step_id']: step for step in steps}

    assert 'fast_local_ci_strict' not in step_map
    assert step_map['policy_fast_changed_only']['enabled'] is True
    assert step_map['policy_fast_changed_only']['host_safe'] is True
    assert step_map['policy_fast_changed_only']['command_host'][-3:] == [
        '--mode',
        'local',
        '--changed-only',
    ]
    assert step_map['changed_tests_fast']['enabled'] is True
    assert step_map['changed_tests_fast']['host_safe'] is True
    assert step_map['changed_tests_fast']['command_host'][-3:] == ['--fast', '--fallback', 'none']
    assert step_map['hosted_ci_template_sync_check']['enabled'] is True
    assert step_map['hosted_ci_template_logic_consistency']['enabled'] is True
    assert (
        step_map['hosted_ci_template_sync_check']['detail']
        == 'strict mode owns semantic validation'
    )
    assert (
        step_map['hosted_ci_template_logic_consistency']['detail']
        == 'strict mode owns semantic validation'
    )


def test_build_pre_push_steps_includes_universal_gate_mirror(monkeypatch):
    monkeypatch.setenv(pre_push_hook.UNIVERSAL_GATE_MIRROR_ENFORCE_ENV, '0')  # noqa: SLF001

    steps = pre_push_hook._build_pre_push_steps(  # noqa: SLF001
        strict_mode=False,
        run_hardening=False,
        template_checks_required=False,
        docker_python='python',
    )

    mirror = next(step for step in steps if step['label'] == 'universal gate mirror')

    assert mirror['enabled'] is True
    assert mirror['soft_fail'] is True
    assert mirror['host_safe'] is True
    assert mirror['command_host'][-4:] == ['--stage', 'push', '--source', 'hook_pre_push']
    assert mirror['command_docker'][-4:] == ['--stage', 'push', '--source', 'hook_pre_push']


def test_build_pre_push_steps_keeps_non_strict_template_checks_scoped():
    steps = pre_push_hook._build_pre_push_steps(  # noqa: SLF001
        strict_mode=False,
        run_hardening=False,
        template_checks_required=False,
        docker_python='python',
    )

    step_map = {step['step_id']: step for step in steps}

    assert step_map['policy_fast_changed_only']['enabled'] is False
    assert step_map['changed_tests_fast']['enabled'] is False
    assert step_map['hosted_ci_template_sync_check']['enabled'] is False
    assert step_map['hosted_ci_template_logic_consistency']['enabled'] is False


def test_run_named_step_soft_fails_when_requested(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(pre_push_hook, '_run', lambda *_args, **_kwargs: 7)

    code = pre_push_hook._run_named_step(  # noqa: SLF001
        tmp_path,
        host_mode=True,
        label='[semantic] universal gate mirror',
        command=[
            'python',
            '-m',
            'scripts.run.run_universal_gate',
            '--stage',
            'push',
            '--source',
            'hook_pre_push',
        ],
        shared_env={'DI_EFFECT_CHANGED_FILES_MANIFEST': 'var/tools/autonomous/cache/pre-push.txt'},
        soft_fail=True,
    )

    captured = capsys.readouterr()

    assert code == 0
    assert (
        'WARN: [semantic] universal gate mirror failed (exit=7); continuing because observe-only.'
        in captured.err
    )


def test_run_named_step_uses_shadow_exec_in_docker_mode(monkeypatch, tmp_path: Path) -> None:
    captured = {}

    def _fake_run_docker_shadow(  # noqa: ANN001
        root,
        *,
        command,
        service,
        sync_back,
        env=None,
        shadow_root=None,
        reuse_shadow_root=False,
        refresh_shadow_root=False,
    ):
        captured['root'] = root
        captured['command'] = list(command)
        captured['service'] = service
        captured['sync_back'] = sync_back
        captured['env'] = env
        captured['shadow_root'] = shadow_root
        captured['reuse_shadow_root'] = reuse_shadow_root
        captured['refresh_shadow_root'] = refresh_shadow_root
        return 0

    monkeypatch.setattr(pre_push_hook, '_shared_run_docker_shadow', _fake_run_docker_shadow)

    code = pre_push_hook._run_named_step(  # noqa: SLF001
        tmp_path,
        host_mode=False,
        label='[semantic] universal gate mirror',
        command=['python', '-m', 'scripts.run.run_universal_gate', '--stage', 'push'],
        shared_env={
            'DI_EFFECT_CHANGED_FILES_MANIFEST': 'var/tools/autonomous/cache/pre-push.txt',
            'PATH': r'C:\Windows\System32',
        },
    )

    assert code == 0
    assert captured['root'] == tmp_path
    assert captured['command'] == [
        'python',
        '-m',
        'scripts.run.run_universal_gate',
        '--stage',
        'push',
    ]
    assert captured['service'] == 'gate-dev'
    assert captured['sync_back'] == 'none'
    assert captured['env'] == {
        'DI_EFFECT_CHANGED_FILES_MANIFEST': 'var/tools/autonomous/cache/pre-push.txt',
        'PATH': r'C:\Windows\System32',
    }
    assert captured['shadow_root'] is None
    assert captured['reuse_shadow_root'] is False
    assert captured['refresh_shadow_root'] is False


def test_run_parallel_named_steps_reuses_shared_shadow_root_in_docker_mode(
    monkeypatch, tmp_path: Path
) -> None:
    records = []

    def _fake_capture(command, *, cwd, env=None):  # noqa: ANN001
        records.append(('capture', list(command), cwd, env))
        return (0, '', '')

    def _fake_shadow_command(  # noqa: ANN001
        *,
        command,
        python_executable,
        module_name,
        service,
        sync_back,
        env=None,
        shadow_root=None,
        reuse_shadow_root=False,
    ):
        _ = (python_executable, module_name, sync_back, env)
        return [
            'shadow-run',
            service,
            str(shadow_root or ''),
            'reuse=1' if reuse_shadow_root else 'reuse=0',
            *list(command),
        ]

    def _fake_prepare_docker_shadow(_root, *, service, shadow_root, env=None):  # noqa: ANN001
        records.append(('prepare', service, shadow_root, dict(env or {})))
        return 0

    def _fake_cleanup_docker_shadow(_root, *, service, shadow_root):  # noqa: ANN001
        records.append(('cleanup', service, shadow_root, {}))
        return 0

    monkeypatch.setattr(pre_push_hook, '_run_capture', _fake_capture)
    monkeypatch.setattr(pre_push_hook, '_shared_docker_shadow_command', _fake_shadow_command)
    monkeypatch.setattr(pre_push_hook, '_shared_prepare_docker_shadow', _fake_prepare_docker_shadow)
    monkeypatch.setattr(pre_push_hook, '_shared_cleanup_docker_shadow', _fake_cleanup_docker_shadow)

    code = pre_push_hook._run_parallel_named_steps(  # noqa: SLF001
        tmp_path,
        host_mode=False,
        steps=[
            (
                '[integration] hosted CI template sync check',
                ['python', '-m', 'scripts.sync.sync_ci_templates'],
            ),
            (
                '[integration] hosted CI template logic consistency',
                ['python', '-m', 'scripts.checks.check_ci_template_consistency'],
            ),
        ],
        shared_env={'DI_EFFECT_CHANGED_FILES_MANIFEST': 'var/tools/autonomous/cache/pre-push.txt'},
        shared_shadow=True,
    )

    assert code == 0
    prepare_records = [record for record in records if record[0] == 'prepare']
    cleanup_records = [record for record in records if record[0] == 'cleanup']
    capture_records = [record for record in records if record[0] == 'capture']
    assert len(prepare_records) == 1
    assert len(cleanup_records) == 1
    shared_root = prepare_records[0][2]
    assert shared_root == cleanup_records[0][2]
    assert len(capture_records) == 2
    for _kind, command, cwd, env in capture_records:
        assert command[0:2] == ['shadow-run', 'gate-dev']
        assert command[2] == shared_root
        assert 'reuse=1' in command
        assert cwd == tmp_path
        assert env is None


def test_run_serial_named_steps_reuses_shared_shadow_root_in_docker_mode(
    monkeypatch, tmp_path: Path
) -> None:
    records = []

    def _fake_run(command, *, cwd, env=None):  # noqa: ANN001
        records.append(('run', list(command), cwd, env))
        return 0

    def _fake_run_docker_shadow(  # noqa: ANN001
        root,
        *,
        command,
        service,
        sync_back,
        env=None,
        shadow_root=None,
        reuse_shadow_root=False,
        refresh_shadow_root=False,
    ):
        records.append(
            (
                'shadow-run',
                root,
                list(command),
                service,
                sync_back,
                dict(env or {}),
                shadow_root,
                reuse_shadow_root,
                refresh_shadow_root,
            )
        )
        return 0

    def _fake_prepare_docker_shadow(_root, *, service, shadow_root, env=None):  # noqa: ANN001
        records.append(('prepare', service, shadow_root, dict(env or {})))
        return 0

    def _fake_cleanup_docker_shadow(_root, *, service, shadow_root):  # noqa: ANN001
        records.append(('cleanup', service, shadow_root, {}))
        return 0

    monkeypatch.setattr(pre_push_hook, '_run', _fake_run)
    monkeypatch.setattr(pre_push_hook, '_shared_run_docker_shadow', _fake_run_docker_shadow)
    monkeypatch.setattr(pre_push_hook, '_shared_prepare_docker_shadow', _fake_prepare_docker_shadow)
    monkeypatch.setattr(pre_push_hook, '_shared_cleanup_docker_shadow', _fake_cleanup_docker_shadow)

    code, stage_seconds = pre_push_hook._run_serial_named_steps(  # noqa: SLF001
        tmp_path,
        steps=[
            {
                'host_mode': False,
                'label': '[semantic] docker-only check A',
                'command': ['python', '-m', 'scripts.run.run_policy'],
                'shared_shadow_safe': True,
                'soft_fail': False,
                'stage_key': 'serial_steps',
            },
            {
                'host_mode': False,
                'label': '[semantic] docker-only check B',
                'command': ['python', '-m', 'scripts.run.run_changed_tests'],
                'shared_shadow_safe': True,
                'soft_fail': False,
                'stage_key': 'serial_steps',
            },
        ],
        shared_env={'DI_EFFECT_CHANGED_FILES_MANIFEST': 'var/tools/autonomous/cache/pre-push.txt'},
    )

    assert code == 0
    assert 'serial_steps' in stage_seconds
    admin_records = [record for record in records if record[0] in {'prepare', 'cleanup'}]
    run_records = [record for record in records if record[0] == 'shadow-run']
    assert admin_records[0][0] == 'prepare'
    assert admin_records[-1][0] == 'cleanup'
    shared_root = admin_records[0][2]
    assert shared_root == admin_records[-1][2]
    assert len(run_records) == 2
    for (
        _kind,
        root,
        command,
        service,
        sync_back,
        env,
        shadow_root,
        reuse_shadow_root,
        refresh_shadow_root,
    ) in run_records:
        assert root == tmp_path
        assert service == 'gate-dev'
        assert sync_back == 'none'
        assert env == {
            'DI_EFFECT_CHANGED_FILES_MANIFEST': 'var/tools/autonomous/cache/pre-push.txt'
        }
        assert shadow_root == shared_root
        assert reuse_shadow_root is True
        assert refresh_shadow_root is False
        assert command[0:2] == ['python', '-m']


def test_read_push_stdin_tolerates_captured_input(monkeypatch) -> None:
    class _BrokenStdin:
        def read(self) -> str:
            raise OSError('captured')

    monkeypatch.setattr(sys, 'stdin', _BrokenStdin())

    assert pre_push_hook._read_push_stdin() == ''  # noqa: SLF001


def test_collect_push_branch_policy_violations_blocks_local_task_and_integration_branches():
    payload = '\n'.join(
        [
            'refs/heads/task/demo abc refs/heads/submit/demo {0}'.format('0' * 40),
            'refs/heads/integration/dev abc refs/heads/submit/demo {0}'.format('0' * 40),
        ]
    )

    violations = pre_push_hook._collect_push_branch_policy_violations(payload)  # noqa: SLF001

    assert any(
        'Local task branch task/demo must not be published directly' in item for item in violations
    )
    assert any(
        'Local integration branch integration/dev is proof-only' in item for item in violations
    )


def test_collect_push_branch_policy_violations_blocks_remote_task_integration_and_protected_refs():
    payload = '\n'.join(
        [
            'refs/heads/submit/demo abc refs/heads/task/demo {0}'.format('0' * 40),
            'refs/heads/submit/demo abc refs/heads/integration/dev {0}'.format('0' * 40),
            'refs/heads/submit/demo abc refs/heads/dev {0}'.format('0' * 40),
            'refs/heads/submit/demo abc refs/heads/master {0}'.format('0' * 40),
        ]
    )

    violations = pre_push_hook._collect_push_branch_policy_violations(payload)  # noqa: SLF001

    assert any(
        'Remote task branch publication is blocked for task/demo' in item for item in violations
    )
    assert any(
        'Remote integration branch publication is blocked for integration/dev' in item
        for item in violations
    )
    assert any('Direct push to integration branch dev is blocked' in item for item in violations)
    assert any('Direct push to release branch master is blocked' in item for item in violations)


def test_collect_push_branch_policy_violations_blocks_non_review_sources_for_review_publication():
    payload = 'refs/heads/feature/demo abc refs/heads/submit/demo {0}'.format('0' * 40)

    violations = pre_push_hook._collect_push_branch_policy_violations(payload)  # noqa: SLF001

    assert any(
        'Remote review branch publication is blocked for submit/demo' in item for item in violations
    )


def test_collect_push_branch_policy_violations_resolves_head_before_review_publication(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        pre_push_hook, '_resolve_active_head_branch_name', lambda _root: 'task/demo'
    )

    payload = 'HEAD abc refs/heads/submit/demo {0}'.format('0' * 40)
    violations = pre_push_hook._collect_push_branch_policy_violations(  # noqa: SLF001
        payload,
        root=tmp_path,
    )

    assert any(
        'Local task branch task/demo must not be published directly' in item for item in violations
    )


def test_collect_push_branch_policy_violations_blocks_review_branch_retargeting():
    payload = 'refs/heads/submit/demo abc refs/heads/feature/demo {0}'.format('0' * 40)

    violations = pre_push_hook._collect_push_branch_policy_violations(payload)  # noqa: SLF001

    assert any(
        'Local review branch submit/demo must publish to remote submit/* branches only' in item
        for item in violations
    )


def test_collect_push_branch_policy_violations_allows_submit_to_submit_publication():
    payload = 'refs/heads/submit/demo abc refs/heads/submit/review-demo {0}'.format('0' * 40)

    violations = pre_push_hook._collect_push_branch_policy_violations(payload)  # noqa: SLF001

    assert violations == ()


def test_collect_push_branch_policy_violations_delegates_to_shared_evaluator(
    monkeypatch, tmp_path: Path
) -> None:
    seen = {}

    class _FakeEvaluator:
        @staticmethod
        def collect_push_publication_violations(  # noqa: ANN001
            *,
            local_branch,
            remote_branch,
            restricted_branch_push_env,
        ):
            seen['local_branch'] = local_branch
            seen['remote_branch'] = remote_branch
            seen['restricted_branch_push_env'] = restricted_branch_push_env
            return ('shared violation',)

    monkeypatch.setattr(pre_push_hook, '_load_branch_promotion_evaluator', lambda: _FakeEvaluator)

    violations = pre_push_hook._collect_push_branch_policy_violations(  # noqa: SLF001
        'refs/heads/submit/demo abc refs/heads/dev {0}'.format('0' * 40),
        root=tmp_path,
    )

    assert violations == ('shared violation',)
    assert seen == {
        'local_branch': 'submit/demo',
        'remote_branch': 'dev',
        'restricted_branch_push_env': pre_push_hook.ALLOW_RESTRICTED_BRANCH_PUSH_ENV,
    }


def test_run_push_branch_policy_allows_break_glass_override(monkeypatch, capsys) -> None:
    monkeypatch.setenv(pre_push_hook.ALLOW_RESTRICTED_BRANCH_PUSH_ENV, '1')  # noqa: SLF001

    code = pre_push_hook._run_push_branch_policy(  # noqa: SLF001
        'HEAD abc refs/heads/dev {0}'.format('0' * 40)
    )

    captured = capsys.readouterr()

    assert code == 0
    assert pre_push_hook.ALLOW_RESTRICTED_BRANCH_PUSH_ENV in captured.out


def test_main_skips_docker_gate_when_only_host_safe_steps(monkeypatch, tmp_path: Path):
    serial_batches = []
    parallel_calls = []
    monkeypatch.delenv(pre_push_hook.PRE_PUSH_STRICT_ENV, raising=False)  # noqa: SLF001
    monkeypatch.delenv(pre_push_hook.PRE_PUSH_HARDENING_ENV, raising=False)  # noqa: SLF001
    monkeypatch.setattr(pre_push_hook, '_repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        pre_push_hook,
        '_resolve_template_check_scope',
        lambda _root: ({'docs/guide.md'}, False),
    )
    monkeypatch.setattr(pre_push_hook, '_emit_execution_plan', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(pre_push_hook, '_reap_stale_index_lock', lambda _root: None)
    monkeypatch.setattr(pre_push_hook, '_build_shared_env', lambda _root, _changed: {})
    monkeypatch.setattr(pre_push_hook, '_run_primary_worktree_guard', lambda _root: 0)
    monkeypatch.setattr(
        pre_push_hook, '_steps_require_docker_gate', lambda _steps, host_mode: False
    )
    monkeypatch.setattr(
        pre_push_hook,
        '_ensure_docker_gate',
        lambda _root: (_ for _ in ()).throw(AssertionError('docker gate should not start')),
    )
    monkeypatch.setattr(pre_push_hook, '_git_ops_guard', lambda _root: nullcontext())
    monkeypatch.setattr(pre_push_hook, '_pre_push_guard', lambda _root: nullcontext())
    monkeypatch.setattr(
        pre_push_hook,
        '_finalize_pre_push',
        lambda **kwargs: int(kwargs['exit_code']),
    )

    def _fake_run_serial_named_steps(  # noqa: ANN001
        _root, *, steps, shared_env=None
    ):
        serial_batches.append(
            {
                'steps': [dict(step) for step in steps],
                'shared_env': dict(shared_env or {}),
            }
        )
        return 0, {'serial_steps': 0.0}

    def _fake_run_parallel_named_steps(  # noqa: ANN001
        _root, *, host_mode, steps, shared_env=None, shared_shadow
    ):
        parallel_calls.append(
            {
                'host_mode': host_mode,
                'steps': [(label, list(command)) for label, command in steps],
                'shared_env': dict(shared_env or {}),
                'shared_shadow': shared_shadow,
            }
        )
        return 0

    monkeypatch.setattr(pre_push_hook, '_run_serial_named_steps', _fake_run_serial_named_steps)
    monkeypatch.setattr(pre_push_hook, '_run_parallel_named_steps', _fake_run_parallel_named_steps)

    code = pre_push_hook.main()

    assert code == 0
    assert len(serial_batches) == 1
    serial_steps = serial_batches[0]['steps']
    assert [step['label'] for step in serial_steps] == [
        '[semantic] universal gate',
        '[semantic] universal gate mirror',
    ]
    assert serial_steps[0]['command'][1:3] == ['-m', 'scripts.run.run_universal_gate']
    assert serial_steps[1]['soft_fail'] is False
    assert parallel_calls == []


def test_main_strict_mode_skips_docker_gate_with_direct_host_safe_steps(
    monkeypatch, tmp_path: Path
):
    serial_batches = []
    parallel_calls = []

    monkeypatch.setenv(pre_push_hook.PRE_PUSH_STRICT_ENV, '1')  # noqa: SLF001
    monkeypatch.setattr(pre_push_hook, '_repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        pre_push_hook,
        '_resolve_template_check_scope',
        lambda _root: (set(), False),
    )
    monkeypatch.setattr(pre_push_hook, '_emit_execution_plan', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(pre_push_hook, '_reap_stale_index_lock', lambda _root: None)
    monkeypatch.setattr(pre_push_hook, '_build_shared_env', lambda _root, _changed: {})
    monkeypatch.setattr(pre_push_hook, '_run_primary_worktree_guard', lambda _root: 0)
    monkeypatch.setattr(
        pre_push_hook, '_steps_require_docker_gate', lambda _steps, host_mode: False
    )
    monkeypatch.setattr(
        pre_push_hook,
        '_ensure_docker_gate',
        lambda _root: (_ for _ in ()).throw(AssertionError('docker gate should not start')),
    )
    monkeypatch.setattr(pre_push_hook, '_git_ops_guard', lambda _root: nullcontext())
    monkeypatch.setattr(pre_push_hook, '_pre_push_guard', lambda _root: nullcontext())
    monkeypatch.setattr(
        pre_push_hook,
        '_finalize_pre_push',
        lambda **kwargs: int(kwargs['exit_code']),
    )

    def _fake_run_serial_named_steps(  # noqa: ANN001
        _root, *, steps, shared_env=None
    ):
        serial_batches.append(
            {
                'steps': [dict(step) for step in steps],
                'shared_env': dict(shared_env or {}),
            }
        )
        return 0, {'serial_steps': 0.0}

    def _fake_run_parallel_named_steps(  # noqa: ANN001
        _root, *, host_mode, steps, shared_env=None, shared_shadow
    ):
        parallel_calls.append(
            {
                'host_mode': host_mode,
                'steps': [(label, list(command)) for label, command in steps],
                'shared_env': dict(shared_env or {}),
                'shared_shadow': shared_shadow,
            }
        )
        return 0

    monkeypatch.setattr(pre_push_hook, '_run_serial_named_steps', _fake_run_serial_named_steps)
    monkeypatch.setattr(pre_push_hook, '_run_parallel_named_steps', _fake_run_parallel_named_steps)

    code = pre_push_hook.main()

    assert code == 0
    serial_calls = [step for batch in serial_batches for step in batch['steps']]
    assert [call['label'] for call in serial_calls] == [
        '[structural] collaboration hardening check',
        '[semantic] universal gate',
        '[semantic] universal gate mirror',
        '[semantic] policy changed-only check',
        '[semantic] changed tests fast check',
    ]
    assert serial_calls[2]['soft_fail'] is False
    assert len(parallel_calls) == 1
    assert parallel_calls[0]['host_mode'] is True
    assert parallel_calls[0]['shared_shadow'] is False
    assert [label for label, _command in parallel_calls[0]['steps']] == [
        '[integration] hosted CI template sync check',
        '[integration] hosted CI template logic consistency',
    ]


def test_hook_uses_shared_tool_stack_defaults():
    assert pre_push_hook.DOCKER_GATE_PROJECT_NAME == AUTONOMY_COMPOSE_PROJECT_NAME
    assert Path(AUTONOMY_COMPOSE_REL) == pre_push_hook.DOCKER_GATE_COMPOSE_RELATIVE


def test_compose_base_command_uses_canonical_tools_env_file(monkeypatch, tmp_path: Path):
    env_file = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    monkeypatch.setattr(pre_push_hook, 'resolve_tools_env_file', lambda _root: env_file)

    command = pre_push_hook._compose_base_command(tmp_path)  # noqa: SLF001

    assert command[:4] == ['docker', 'compose', '--env-file', str(env_file)]


def test_collect_push_changed_files_derives_scope_for_new_branch_push(monkeypatch, tmp_path: Path):
    calls = []

    def _fake_capture(command, *, cwd, env=None):  # noqa: ANN001
        _ = cwd
        _ = env
        calls.append(list(command))
        if command[1:3] == ['symbolic-ref', 'refs/remotes/origin/HEAD']:
            return (0, 'refs/remotes/origin/dev\n', '')
        if command[1:4] == ['merge-base', '--fork-point', 'refs/remotes/origin/dev']:
            return (0, 'abc123\n', '')
        if command[1:3] == ['diff', '--name-only']:
            return (0, 'docs/guide.md\npackages/demo.py\n', '')
        raise AssertionError(command)

    monkeypatch.setattr(pre_push_hook, '_run_capture', _fake_capture)

    changed = pre_push_hook._collect_push_changed_files(  # noqa: SLF001
        tmp_path,
        'refs/heads/feature abc refs/heads/feature {0}\n'.format('0' * 40),
    )

    assert changed == {'docs/guide.md', 'packages/demo.py'}
    assert any(command[1:3] == ['symbolic-ref', 'refs/remotes/origin/HEAD'] for command in calls)


def test_write_changed_files_manifest_preserves_known_empty_scope(tmp_path: Path):
    manifest_rel = pre_push_hook._write_changed_files_manifest(tmp_path, set())  # noqa: SLF001

    assert manifest_rel == pre_push_hook.PRE_PUSH_CHANGED_FILES_MANIFEST_RELATIVE.as_posix()
    assert (tmp_path / manifest_rel).read_text(encoding='utf-8') == ''


def test_build_shared_env_includes_mcp_event_log_when_present(tmp_path: Path):
    event_log = tmp_path / 'var' / 'tools' / 'mcp' / 'events.jsonl'
    event_log.parent.mkdir(parents=True, exist_ok=True)
    event_log.write_text('{"event":"mcp_smoke"}\n', encoding='utf-8')

    env = pre_push_hook._build_shared_env(tmp_path, None)  # noqa: SLF001

    assert env['DI_EFFECT_MCP_EVENT_LOG_PATH'] == 'var/tools/mcp/events.jsonl'
