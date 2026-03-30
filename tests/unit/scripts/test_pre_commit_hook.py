"""Tests for .githooks/pre-commit helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import subprocess
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

from di_effect_compat.contextlib import nullcontext
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Helpers
# ============================================================================


def _load_pre_commit_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    script_path = hooks_dir / 'pre-commit'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('pre_commit_hook', str(script_path))
        spec = importlib.util.spec_from_loader('pre_commit_hook', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load pre-commit hook at {script_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


pre_commit_hook = _load_pre_commit_module()

# ============================================================================
# Tests
# ============================================================================


def test_build_pre_commit_steps_disables_semantic_step_without_staged_paths():
    steps = pre_commit_hook._build_pre_commit_steps(  # noqa: SLF001
        staged_paths=[],
        config_exists=True,
        root_artifact_required=False,
    )

    semantic = next(step for step in steps if step['label'] == 'pre-commit hook stage')

    assert semantic['enabled'] is False
    assert semantic['detail'] == 'no staged files'


def test_build_pre_commit_steps_includes_universal_gate_mirror(monkeypatch):
    monkeypatch.delenv(pre_commit_hook.UNIVERSAL_GATE_MIRROR_ENFORCE_ENV, raising=False)  # noqa: SLF001

    steps = pre_commit_hook._build_pre_commit_steps(  # noqa: SLF001
        staged_paths=['packages/demo.py'],
        config_exists=True,
        root_artifact_required=False,
    )

    mirror = next(step for step in steps if step['label'] == 'universal gate mirror')

    assert mirror['enabled'] is True
    assert mirror['detail'] == 'observe-only semantic routing'
    assert mirror['host_safe'] is True
    assert mirror['shared_shadow_safe'] is True


def test_main_skips_docker_gate_when_only_host_safe_steps(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(pre_commit_hook, '_repo_root', lambda: tmp_path)
    monkeypatch.setattr(pre_commit_hook, '_staged_files', lambda: ['packages/demo.py'])
    monkeypatch.setattr(pre_commit_hook, '_check_violations', lambda _paths: {})
    monkeypatch.setattr(pre_commit_hook, '_should_run_root_artifact_check', lambda _root: False)
    monkeypatch.setattr(pre_commit_hook, '_should_use_host_pre_commit', lambda _root: False)
    monkeypatch.setattr(
        pre_commit_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: 0,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_shared_run_primary_worktree_mutation_guard',
        lambda **_kwargs: 0,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_resolve_pre_commit_config_path',
        lambda _root: tmp_path / '.pre-commit-config.yaml',
    )
    monkeypatch.setattr(pre_commit_hook, '_emit_execution_plan', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(pre_commit_hook, '_reap_stale_index_lock', lambda _root: None)
    monkeypatch.setattr(
        pre_commit_hook, '_write_changed_files_manifest', lambda _root, _paths: None
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_ensure_docker_gate',
        lambda _root: (_ for _ in ()).throw(AssertionError('docker gate should not start')),
    )
    monkeypatch.setattr(pre_commit_hook, '_git_ops_guard', lambda _root: nullcontext())
    monkeypatch.setattr(
        pre_commit_hook,
        '_finalize_pre_commit',
        lambda **kwargs: int(kwargs['exit_code']),
    )

    def _fake_run_universal_gate_mirror(  # noqa: ANN001
        _repo_root,
        *,
        host_mode,
        stage,
        manifest_rel_path=None,
        shadow_root=None,
        reuse_shadow_root=False,
    ):
        _ = (shadow_root, reuse_shadow_root)
        captured['host_mode'] = host_mode
        captured['stage'] = stage
        captured['manifest_rel_path'] = manifest_rel_path
        return 0

    monkeypatch.setattr(
        pre_commit_hook,
        '_run_universal_gate_mirror',
        _fake_run_universal_gate_mirror,
    )

    code = pre_commit_hook.main()

    assert code == 0
    assert captured['host_mode'] is True
    assert captured['stage'] == 'commit'
    assert captured['manifest_rel_path'] is None


def test_main_blocks_primary_worktree_mutation_before_gate_start(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(pre_commit_hook, '_repo_root', lambda: tmp_path)
    monkeypatch.setattr(pre_commit_hook, '_staged_files', lambda: ['packages/demo.py'])
    monkeypatch.setattr(pre_commit_hook, '_check_violations', lambda _paths: {})
    monkeypatch.setattr(pre_commit_hook, '_should_run_root_artifact_check', lambda _root: False)
    monkeypatch.setattr(pre_commit_hook, '_should_use_host_pre_commit', lambda _root: False)
    monkeypatch.setattr(
        pre_commit_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: 0,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_shared_run_primary_worktree_mutation_guard',
        lambda **_kwargs: 9,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_resolve_pre_commit_config_path',
        lambda _root: tmp_path / '.pre-commit-config.yaml',
    )
    monkeypatch.setattr(pre_commit_hook, '_emit_execution_plan', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(pre_commit_hook, '_reap_stale_index_lock', lambda _root: None)
    monkeypatch.setattr(
        pre_commit_hook, '_write_changed_files_manifest', lambda _root, _paths: None
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_ensure_docker_gate',
        lambda _root: (_ for _ in ()).throw(AssertionError('docker gate should not start')),
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_finalize_pre_commit',
        lambda **kwargs: int(kwargs['exit_code']),
    )

    code = pre_commit_hook.main()

    assert code == 9


def test_run_universal_gate_mirror_uses_manifest_env(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, *, cwd=None, env=None, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr(pre_commit_hook, '_run', _fake_run)

    code = pre_commit_hook._run_universal_gate_mirror(  # noqa: SLF001
        tmp_path,
        host_mode=True,
        stage='commit',
        manifest_rel_path='var/tools/autonomous/cache/pre-commit-changed-files.txt',
    )

    assert code == 0
    assert captured['command'][-4:] == ['--stage', 'commit', '--source', 'hook_pre_commit']
    assert captured['cwd'] == tmp_path
    assert (
        captured['env'][pre_commit_hook.CHANGED_FILES_MANIFEST_ENV]  # noqa: SLF001
        == 'var/tools/autonomous/cache/pre-commit-changed-files.txt'
    )


def test_has_unstaged_overlap_detects_shared_path():
    result = pre_commit_hook._has_unstaged_overlap(  # noqa: SLF001
        staged_paths=['packages/demo.py', 'tests/test_demo.py'],
        unstaged_paths=['docs/guide.md', 'packages/demo.py'],
    )

    assert result is True


def test_has_unstaged_overlap_ignores_disjoint_paths():
    result = pre_commit_hook._has_unstaged_overlap(  # noqa: SLF001
        staged_paths=['packages/demo.py'],
        unstaged_paths=['docs/guide.md'],
    )

    assert result is False


def test_hook_uses_shared_tool_stack_defaults():
    assert pre_commit_hook.DOCKER_GATE_PROJECT_NAME == AUTONOMY_COMPOSE_PROJECT_NAME
    assert Path(AUTONOMY_COMPOSE_REL) == pre_commit_hook.DOCKER_GATE_COMPOSE_RELATIVE


def test_compose_base_command_uses_canonical_tools_env_file(monkeypatch, tmp_path: Path):
    env_file = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    monkeypatch.setattr(pre_commit_hook, 'resolve_tools_env_file', lambda _root: env_file)

    command = pre_commit_hook._compose_base_command(tmp_path)  # noqa: SLF001

    assert command[:4] == ['docker', 'compose', '--env-file', str(env_file)]


def test_resolve_pre_commit_config_path_prefers_fast_config(monkeypatch, tmp_path: Path):
    (tmp_path / '.pre-commit-config.yaml').write_text('repos: []\n', encoding='utf-8')
    (tmp_path / '.pre-commit-fast.yaml').write_text('repos: []\n', encoding='utf-8')
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_ENFORCE_HEAVY_ENV, raising=False)  # noqa: SLF001
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_ENFORCE_DOC_HEAVY_ENV, raising=False)  # noqa: SLF001

    path = pre_commit_hook._resolve_pre_commit_config_path(tmp_path)  # noqa: SLF001

    assert path == tmp_path / '.pre-commit-fast.yaml'


def test_resolve_pre_commit_config_path_uses_full_config_when_heavy_enforced(
    monkeypatch,
    tmp_path: Path,
):
    (tmp_path / '.pre-commit-config.yaml').write_text('repos: []\n', encoding='utf-8')
    (tmp_path / '.pre-commit-fast.yaml').write_text('repos: []\n', encoding='utf-8')
    monkeypatch.setenv(pre_commit_hook.PRE_COMMIT_ENFORCE_HEAVY_ENV, '1')  # noqa: SLF001
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_ENFORCE_DOC_HEAVY_ENV, raising=False)  # noqa: SLF001

    path = pre_commit_hook._resolve_pre_commit_config_path(tmp_path)  # noqa: SLF001

    assert path == tmp_path / '.pre-commit-config.yaml'


def test_run_pre_commit_result_uses_scoped_runner_for_fast_config(monkeypatch, tmp_path: Path):
    (tmp_path / '.pre-commit-fast.yaml').write_text('repos: []\n', encoding='utf-8')
    captured = {}

    def fake_run_with_index_lock_retry_result(command, *, repo_root, env=None):  # noqa: ANN001
        captured['command'] = list(command)
        captured['repo_root'] = repo_root
        captured['env'] = dict(env or {})
        return subprocess.CompletedProcess(
            list(command),
            0,
            stdout='',
            stderr='',
        )

    monkeypatch.setattr(
        pre_commit_hook,
        '_run_with_index_lock_retry_result',
        fake_run_with_index_lock_retry_result,
    )

    result = pre_commit_hook._run_pre_commit_result(  # noqa: SLF001
        tmp_path,
        host_mode=True,
        manifest_rel_path='var/tools/autonomous/cache/pre-commit-changed-files.txt',
        target_paths=['pkg/demo.py'],
    )

    assert result.returncode == 0
    assert captured['repo_root'] == tmp_path
    assert captured['command'][:3] == [sys.executable, '-m', 'scripts.run.run_scoped_pre_commit']
    assert '--pre-commit-config' in captured['command']
    assert str(tmp_path / '.pre-commit-fast.yaml') in captured['command']
    assert '--files' not in captured['command']


def test_run_pre_commit_result_uses_fast_config_for_docker_scope(monkeypatch, tmp_path: Path):
    (tmp_path / '.pre-commit-fast.yaml').write_text('repos: []\n', encoding='utf-8')
    captured = {}

    def fake_run_with_index_lock_retry_result(command, *, repo_root, env=None):  # noqa: ANN001
        captured['command'] = list(command)
        captured['repo_root'] = repo_root
        captured['env'] = dict(env or {})
        return subprocess.CompletedProcess(
            list(command),
            0,
            stdout='',
            stderr='',
        )

    monkeypatch.setattr(
        pre_commit_hook,
        '_run_with_index_lock_retry_result',
        fake_run_with_index_lock_retry_result,
    )
    monkeypatch.setattr(pre_commit_hook, 'resolve_tools_env_file', lambda _root: None)

    result = pre_commit_hook._run_pre_commit_result(  # noqa: SLF001
        tmp_path,
        host_mode=False,
        manifest_rel_path='var/tools/autonomous/cache/pre-commit-changed-files.txt',
        target_paths=['pkg/demo.py'],
    )

    assert result.returncode == 0
    assert captured['repo_root'] == tmp_path
    assert captured['command'][:3] == [
        sys.executable,
        '-m',
        'scripts.run.run_docker_shadow_exec',
    ]
    assert '--sync-back' in captured['command']
    assert 'worktree' in captured['command']
    assert 'scripts.run.run_scoped_pre_commit' in captured['command']
    assert '.pre-commit-fast.yaml' in captured['command']


def test_run_pre_commit_result_reuses_explicit_shadow_root_in_docker_mode(
    monkeypatch,
    tmp_path: Path,
):
    (tmp_path / '.pre-commit-fast.yaml').write_text('repos: []\n', encoding='utf-8')
    captured = {}

    def fake_run_with_index_lock_retry_result(command, *, repo_root, env=None):  # noqa: ANN001
        captured['command'] = list(command)
        captured['repo_root'] = repo_root
        captured['env'] = dict(env or {})
        return subprocess.CompletedProcess(
            list(command),
            0,
            stdout='',
            stderr='',
        )

    monkeypatch.setattr(
        pre_commit_hook,
        '_run_with_index_lock_retry_result',
        fake_run_with_index_lock_retry_result,
    )

    result = pre_commit_hook._run_pre_commit_result(  # noqa: SLF001
        tmp_path,
        host_mode=False,
        manifest_rel_path='var/tools/autonomous/cache/pre-commit-changed-files.txt',
        target_paths=['pkg/demo.py'],
        shadow_root='/tmp/di-effect-shadow/shared-pre-commit',
        reuse_shadow_root=True,
    )

    assert result.returncode == 0
    assert captured['repo_root'] == tmp_path
    assert '--shadow-root' in captured['command']
    assert '/tmp/di-effect-shadow/shared-pre-commit' in captured['command']
    assert '--reuse-shadow-root' in captured['command']


def test_run_root_artifact_heal_uses_host_even_when_docker_mode(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, *, cwd=None, capture=None, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['capture'] = capture

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr(pre_commit_hook, '_run', _fake_run)

    code = pre_commit_hook._run_root_artifact_heal(tmp_path, host_mode=False)  # noqa: SLF001

    assert code == 0
    assert captured['command'] == [
        sys.executable,
        '-m',
        'scripts.maintenance.heal_mcp_memory_root_pollution',
    ]
    assert captured['cwd'] == tmp_path
    assert captured['capture'] is False


def test_run_root_artifact_policy_uses_host_even_when_docker_mode(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, *, cwd=None, capture=None, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['capture'] = capture

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr(pre_commit_hook, '_run', _fake_run)
    monkeypatch.setattr(pre_commit_hook, '_mark_root_artifact_check_success', lambda _root: None)

    code = pre_commit_hook._run_root_artifact_policy(tmp_path, host_mode=False)  # noqa: SLF001

    assert code == 0
    assert captured['command'] == [
        sys.executable,
        '-m',
        'scripts.checks.check_root_artifacts',
    ]
    assert captured['cwd'] == tmp_path
    assert captured['capture'] is False


def test_run_pre_commit_with_autofix_falls_back_when_windows_argv_too_long(
    monkeypatch,
    tmp_path,
):
    calls = []

    monkeypatch.setattr(pre_commit_hook, '_unstaged_files', lambda _repo_root: [])
    monkeypatch.setattr(pre_commit_hook, '_env_int', lambda *_a, **_kw: 0)

    def fake_run_pre_commit_result(
        repo_root,
        *,
        host_mode,
        manifest_rel_path=None,
        target_paths=None,
        shadow_root=None,
        reuse_shadow_root=False,
    ):
        _ = (shadow_root, reuse_shadow_root)
        calls.append(list(target_paths or []))
        if target_paths:
            exc = OSError('argv too long')
            exc.winerror = 206
            raise exc
        return subprocess.CompletedProcess(
            ['pre-commit', 'run'],
            0,
            stdout='',
            stderr='',
        )

    monkeypatch.setattr(pre_commit_hook, '_run_pre_commit_result', fake_run_pre_commit_result)

    result = pre_commit_hook._run_pre_commit_with_autofix(  # noqa: SLF001
        tmp_path,
        host_mode=False,
        staged_paths=['pkg/a.py', 'pkg/b.py'],
        manifest_rel_path=None,
    )

    assert result == 0
    assert calls == [['pkg/a.py', 'pkg/b.py'], []]


def test_can_scope_autofix_retry_only_for_autofix_failures():
    assert (
        pre_commit_hook._can_scope_autofix_retry(  # noqa: SLF001
            '\n'.join(
                [
                    'fix end of files.........................................................Failed',
                    '- hook id: end-of-file-fixer',
                    '- exit code: 1',
                    '- files were modified by this hook',
                ]
            )
        )
        is True
    )
    assert (
        pre_commit_hook._can_scope_autofix_retry(  # noqa: SLF001
            '\n'.join(
                [
                    'Ruff lint (changed files)................................................Failed',
                    '- hook id: ruff',
                    '- exit code: 1',
                ]
            )
        )
        is False
    )


def test_run_pre_commit_with_autofix_reruns_only_autostaged_paths_for_autofix_only_failure(
    monkeypatch,
    tmp_path,
):
    calls = []
    staged_chunks = []
    unstaged_states = iter(
        [
            [],
            ['docs/fixed.md'],
            [],
        ]
    )
    results = iter(
        [
            subprocess.CompletedProcess(
                ['pre-commit', 'run'],
                1,
                stdout='\n'.join(
                    [
                        'fix end of files.........................................................Failed',
                        '- hook id: end-of-file-fixer',
                        '- exit code: 1',
                        '- files were modified by this hook',
                    ]
                ),
                stderr='',
            ),
            subprocess.CompletedProcess(
                ['pre-commit', 'run'],
                0,
                stdout='',
                stderr='',
            ),
        ]
    )

    monkeypatch.setattr(
        pre_commit_hook, '_unstaged_files', lambda _repo_root: next(unstaged_states)
    )
    monkeypatch.setattr(pre_commit_hook, '_env_int', lambda *_a, **_kw: 1)
    monkeypatch.setattr(
        pre_commit_hook,
        '_stage_paths',
        lambda _repo_root, paths: staged_chunks.append(list(paths)) or 0,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_write_changed_files_manifest',
        lambda _repo_root, paths: 'var/tools/autonomous/cache/pre-commit-changed-files.txt',
    )

    def fake_run_pre_commit_result(
        repo_root,
        *,
        host_mode,
        manifest_rel_path=None,
        target_paths=None,
        shadow_root=None,
        reuse_shadow_root=False,
    ):
        _ = (repo_root, host_mode, manifest_rel_path, shadow_root, reuse_shadow_root)
        calls.append(list(target_paths or []))
        return next(results)

    monkeypatch.setattr(pre_commit_hook, '_run_pre_commit_result', fake_run_pre_commit_result)

    result = pre_commit_hook._run_pre_commit_with_autofix(  # noqa: SLF001
        tmp_path,
        host_mode=False,
        staged_paths=['docs/fixed.md', 'packages/demo.py'],
        manifest_rel_path=None,
    )

    assert result == 0
    assert staged_chunks == [['docs/fixed.md']]
    assert calls == [['docs/fixed.md', 'packages/demo.py'], ['docs/fixed.md']]


def test_run_pre_commit_with_autofix_rematerializes_shadow_root_after_host_stage(
    monkeypatch,
    tmp_path,
):
    calls = []
    unstaged_states = iter(
        [
            [],
            ['docs/fixed.md'],
            [],
        ]
    )
    results = iter(
        [
            subprocess.CompletedProcess(
                ['pre-commit', 'run'],
                1,
                stdout='\n'.join(
                    [
                        'fix end of files.........................................................Failed',
                        '- hook id: end-of-file-fixer',
                        '- exit code: 1',
                        '- files were modified by this hook',
                    ]
                ),
                stderr='',
            ),
            subprocess.CompletedProcess(
                ['pre-commit', 'run'],
                0,
                stdout='',
                stderr='',
            ),
        ]
    )

    monkeypatch.setattr(
        pre_commit_hook, '_unstaged_files', lambda _repo_root: next(unstaged_states)
    )
    monkeypatch.setattr(pre_commit_hook, '_env_int', lambda *_a, **_kw: 1)
    monkeypatch.setattr(pre_commit_hook, '_stage_paths', lambda *_a, **_kw: 0)
    monkeypatch.setattr(
        pre_commit_hook,
        '_write_changed_files_manifest',
        lambda _repo_root, _paths: 'var/tools/autonomous/cache/pre-commit-changed-files.txt',
    )

    def fake_run_pre_commit_result(  # noqa: ANN001
        repo_root,
        *,
        host_mode,
        manifest_rel_path=None,
        target_paths=None,
        shadow_root=None,
        reuse_shadow_root=False,
    ):
        _ = (repo_root, host_mode, manifest_rel_path)
        calls.append(
            {
                'target_paths': list(target_paths or []),
                'shadow_root': shadow_root,
                'reuse_shadow_root': reuse_shadow_root,
            }
        )
        return next(results)

    monkeypatch.setattr(pre_commit_hook, '_run_pre_commit_result', fake_run_pre_commit_result)

    result = pre_commit_hook._run_pre_commit_with_autofix(  # noqa: SLF001
        tmp_path,
        host_mode=False,
        staged_paths=['docs/fixed.md', 'packages/demo.py'],
        manifest_rel_path=None,
        shadow_root='/tmp/di-effect-shadow/shared-pre-commit',
        reuse_shadow_root=True,
    )

    assert result == 0
    assert calls == [
        {
            'target_paths': ['docs/fixed.md', 'packages/demo.py'],
            'shadow_root': '/tmp/di-effect-shadow/shared-pre-commit',
            'reuse_shadow_root': True,
        },
        {
            'target_paths': ['docs/fixed.md'],
            'shadow_root': '/tmp/di-effect-shadow/shared-pre-commit',
            'reuse_shadow_root': False,
        },
    ]


def test_main_reuses_shared_shadow_root_across_docker_semantic_batch(
    monkeypatch,
    tmp_path: Path,
):
    shadow_admin_calls = []
    hook_run_calls = []
    mirror_calls = []
    pre_commit_calls = []

    monkeypatch.setattr(pre_commit_hook, '_repo_root', lambda: tmp_path)
    monkeypatch.setattr(pre_commit_hook, '_staged_files', lambda: ['packages/demo.py'])
    monkeypatch.setattr(pre_commit_hook, '_check_violations', lambda _paths: {})
    monkeypatch.setattr(pre_commit_hook, '_should_run_root_artifact_check', lambda _root: False)
    monkeypatch.setattr(pre_commit_hook, '_should_use_host_pre_commit', lambda _root: False)
    monkeypatch.setattr(
        pre_commit_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: 0,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_shared_run_primary_worktree_mutation_guard',
        lambda **_kwargs: 0,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_resolve_pre_commit_config_path',
        lambda _root: tmp_path / '.pre-commit-config.yaml',
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_build_pre_commit_steps',
        lambda **_kwargs: [
            {
                'label': 'universal gate mirror',
                'group': 'semantic',
                'enabled': True,
                'detail': 'observe-only semantic routing',
                'host_safe': False,
                'shared_shadow_safe': True,
                'stage_key': 'hook_stage',
            },
            {
                'label': 'pre-commit hook stage',
                'group': 'semantic',
                'enabled': True,
                'detail': 'staged scope present',
                'host_safe': False,
                'shared_shadow_safe': True,
                'stage_key': 'hook_stage',
            },
        ],
    )
    monkeypatch.setattr(pre_commit_hook, '_emit_execution_plan', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(pre_commit_hook, '_reap_stale_index_lock', lambda _root: None)
    monkeypatch.setattr(
        pre_commit_hook,
        '_write_changed_files_manifest',
        lambda _root, _paths: 'var/tools/autonomous/cache/pre-commit-changed-files.txt',
    )
    monkeypatch.setattr(pre_commit_hook, '_ensure_docker_gate', lambda _root: 0)
    monkeypatch.setattr(pre_commit_hook, '_git_ops_guard', lambda _root: nullcontext())
    monkeypatch.setattr(
        pre_commit_hook,
        '_build_universal_gate_env',
        lambda *, manifest_rel_path=None: {
            pre_commit_hook.CHANGED_FILES_MANIFEST_ENV: manifest_rel_path  # noqa: SLF001
        },
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_finalize_pre_commit',
        lambda **kwargs: int(kwargs['exit_code']),
    )

    def _fake_shadow_admin_command(  # noqa: ANN001
        *, action, python_executable, module_name, service, shadow_root, env=None
    ):
        _ = (python_executable, module_name)
        shadow_admin_calls.append(
            {
                'action': action,
                'service': service,
                'shadow_root': shadow_root,
                'env': dict(env or {}),
            }
        )
        return ['shadow-admin', action, service, shadow_root]

    def _fake_hook_run_command(command, *, cwd, capture=False):  # noqa: ANN001
        hook_run_calls.append(
            {
                'command': list(command),
                'cwd': cwd,
                'capture': capture,
            }
        )
        return 0

    def _fake_run_universal_gate_mirror(  # noqa: ANN001
        _repo_root,
        *,
        host_mode,
        stage,
        manifest_rel_path=None,
        shadow_root=None,
        reuse_shadow_root=False,
    ):
        mirror_calls.append(
            {
                'host_mode': host_mode,
                'stage': stage,
                'manifest_rel_path': manifest_rel_path,
                'shadow_root': shadow_root,
                'reuse_shadow_root': reuse_shadow_root,
            }
        )
        return 0

    def _fake_run_pre_commit_with_autofix(  # noqa: ANN001
        _repo_root,
        *,
        host_mode,
        staged_paths,
        manifest_rel_path=None,
        shadow_root=None,
        reuse_shadow_root=False,
    ):
        pre_commit_calls.append(
            {
                'host_mode': host_mode,
                'staged_paths': list(staged_paths),
                'manifest_rel_path': manifest_rel_path,
                'shadow_root': shadow_root,
                'reuse_shadow_root': reuse_shadow_root,
            }
        )
        return 0

    monkeypatch.setattr(
        pre_commit_hook,
        '_shared_docker_shadow_admin_command',
        _fake_shadow_admin_command,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_hook_run_command',
        _fake_hook_run_command,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_run_universal_gate_mirror',
        _fake_run_universal_gate_mirror,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_run_pre_commit_with_autofix',
        _fake_run_pre_commit_with_autofix,
    )

    code = pre_commit_hook.main()
    shared_shadow_root = shadow_admin_calls[0]['shadow_root']

    assert code == 0
    assert shadow_admin_calls == [
        {
            'action': 'prepare',
            'service': 'gate-dev',
            'shadow_root': shared_shadow_root,
            'env': {
                pre_commit_hook.CHANGED_FILES_MANIFEST_ENV: (  # noqa: SLF001
                    'var/tools/autonomous/cache/pre-commit-changed-files.txt'
                )
            },
        },
        {
            'action': 'cleanup',
            'service': 'gate-dev',
            'shadow_root': shared_shadow_root,
            'env': {},
        },
    ]
    assert hook_run_calls == [
        {
            'command': [
                'shadow-admin',
                'prepare',
                'gate-dev',
                shared_shadow_root,
            ],
            'cwd': tmp_path,
            'capture': False,
        },
        {
            'command': [
                'shadow-admin',
                'cleanup',
                'gate-dev',
                shared_shadow_root,
            ],
            'cwd': tmp_path,
            'capture': False,
        },
    ]
    assert mirror_calls == [
        {
            'host_mode': False,
            'stage': 'commit',
            'manifest_rel_path': 'var/tools/autonomous/cache/pre-commit-changed-files.txt',
            'shadow_root': shared_shadow_root,
            'reuse_shadow_root': True,
        }
    ]
    assert pre_commit_calls == [
        {
            'host_mode': False,
            'staged_paths': ['packages/demo.py'],
            'manifest_rel_path': 'var/tools/autonomous/cache/pre-commit-changed-files.txt',
            'shadow_root': shared_shadow_root,
            'reuse_shadow_root': True,
        }
    ]


def test_build_pre_commit_env_skips_expensive_semantic_hooks_by_default(monkeypatch):
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_ENFORCE_HEAVY_ENV, raising=False)  # noqa: SLF001
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_SKIP_HEAVY_ENV, raising=False)  # noqa: SLF001
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_ENFORCE_DOC_HEAVY_ENV, raising=False)  # noqa: SLF001
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_SKIP_DOC_HEAVY_ENV, raising=False)  # noqa: SLF001

    env = pre_commit_hook._build_pre_commit_env()  # noqa: SLF001
    skipped = set(str(env['SKIP']).split(','))

    assert {'pydoclint', 'mypy', 'ty'} <= skipped
    assert {'check-package-data-layout', 'run-package-metadata-policy'} <= skipped
