"""Docker shadow tests for .githooks/pre-commit helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import subprocess
from pathlib import Path

from di_effect_compat.contextlib import nullcontext

# ============================================================================
# Helpers
# ============================================================================


def _load_pre_commit_hook():
    support_path = Path(__file__).with_name('_pre_commit_hook_support.py')
    spec = importlib.util.spec_from_file_location('_pre_commit_hook_support', support_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Unable to load pre-commit hook support at {support_path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.pre_commit_hook


def _load_shadow_batch():
    hooks_path = Path(__file__).resolve().parents[3] / '.githooks' / '_shadow_batch.py'
    spec = importlib.util.spec_from_file_location('_shadow_batch_test_support', hooks_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Unable to load shadow batch helper at {hooks_path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pre_commit_hook = _load_pre_commit_hook()
shadow_batch = _load_shadow_batch()

# ============================================================================
# Tests
# ============================================================================


def test_shared_shadow_root_falls_back_when_time_ns_is_unavailable(monkeypatch):
    monkeypatch.delattr(shadow_batch.time, 'time_ns', raising=False)  # noqa: SLF001
    monkeypatch.setattr(shadow_batch.time, 'time', lambda: 12.3456789)  # noqa: SLF001
    monkeypatch.setattr(shadow_batch.os, 'getpid', lambda: 321)  # noqa: SLF001

    shadow_root = shadow_batch._shared_shadow_root()  # noqa: SLF001

    assert shadow_root == '/tmp/di-effect-shadow/repo-hook-shared-321-12345678900'


def test_run_pre_commit_result_uses_fast_config_for_docker_scope(monkeypatch, tmp_path: Path):
    (tmp_path / '.pre-commit-fast.yaml').write_text('repos: []\n', encoding='utf-8')
    captured = {}

    def fake_run_docker_shadow_result(  # noqa: ANN001
        repo_root,
        *,
        command,
        service,
        sync_back,
        env=None,
        shadow_root=None,
        reuse_shadow_root=False,
        refresh_shadow_root=False,
    ):
        captured['command'] = list(command)
        captured['repo_root'] = repo_root
        captured['service'] = service
        captured['sync_back'] = sync_back
        captured['env'] = dict(env or {})
        captured['shadow_root'] = shadow_root
        captured['reuse_shadow_root'] = reuse_shadow_root
        captured['refresh_shadow_root'] = refresh_shadow_root
        return subprocess.CompletedProcess(
            list(command),
            0,
            stdout='',
            stderr='',
        )

    monkeypatch.setattr(
        pre_commit_hook,
        '_run_docker_shadow_result',
        fake_run_docker_shadow_result,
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
    assert captured['command'][:3] == ['python', '-m', 'scripts.run.run_scoped_pre_commit']
    assert captured['service'] == 'gate-dev'
    assert captured['sync_back'] == 'worktree'
    assert captured['reuse_shadow_root'] is False
    assert captured['refresh_shadow_root'] is True
    assert '--pre-commit-config' in captured['command']
    assert '.pre-commit-fast.yaml' in captured['command']
    assert str(captured['shadow_root']).startswith('/tmp/di-effect-shadow/repo-hook-cache/')


def test_run_pre_commit_result_reuses_explicit_shadow_root_in_docker_mode(
    monkeypatch,
    tmp_path: Path,
):
    (tmp_path / '.pre-commit-fast.yaml').write_text('repos: []\n', encoding='utf-8')
    captured = {}

    def fake_run_docker_shadow_result(  # noqa: ANN001
        repo_root,
        *,
        command,
        service,
        sync_back,
        env=None,
        shadow_root=None,
        reuse_shadow_root=False,
        refresh_shadow_root=False,
    ):
        captured['command'] = list(command)
        captured['repo_root'] = repo_root
        captured['service'] = service
        captured['sync_back'] = sync_back
        captured['env'] = dict(env or {})
        captured['shadow_root'] = shadow_root
        captured['reuse_shadow_root'] = reuse_shadow_root
        captured['refresh_shadow_root'] = refresh_shadow_root
        return subprocess.CompletedProcess(
            list(command),
            0,
            stdout='',
            stderr='',
        )

    monkeypatch.setattr(
        pre_commit_hook,
        '_run_docker_shadow_result',
        fake_run_docker_shadow_result,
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
    assert captured['service'] == 'gate-dev'
    assert captured['sync_back'] == 'worktree'
    assert captured['shadow_root'] == '/tmp/di-effect-shadow/shared-pre-commit'
    assert captured['reuse_shadow_root'] is True
    assert captured['refresh_shadow_root'] is False


def test_main_reuses_shared_shadow_root_across_docker_semantic_batch(
    monkeypatch,
    tmp_path: Path,
):
    shadow_admin_calls = []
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

    def _fake_prepare_docker_shadow(  # noqa: ANN001
        _repo_root,
        *,
        service,
        shadow_root,
        env=None,
    ):
        shadow_admin_calls.append(
            {
                'action': 'prepare',
                'service': service,
                'shadow_root': shadow_root,
                'env': dict(env or {}),
            }
        )
        return 0

    def _fake_cleanup_docker_shadow(_repo_root, *, service, shadow_root):  # noqa: ANN001
        shadow_admin_calls.append(
            {
                'action': 'cleanup',
                'service': service,
                'shadow_root': shadow_root,
                'env': {},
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
        '_prepare_docker_shadow',
        _fake_prepare_docker_shadow,
    )
    monkeypatch.setattr(
        pre_commit_hook,
        '_cleanup_docker_shadow',
        _fake_cleanup_docker_shadow,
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
