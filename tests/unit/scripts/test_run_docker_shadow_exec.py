"""Tests for scripts.run.run_docker_shadow_exec helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from scripts.run import docker_shadow_materialization
from scripts.run import run_docker_shadow_exec

# ============================================================================
# Tests
# ============================================================================


def test_normalize_remainder_strips_double_dash():
    result = run_docker_shadow_exec._normalize_remainder(  # noqa: SLF001
        ['--', 'python', '-m', 'scripts.run.run_ci_pipeline']
    )

    assert result == ['python', '-m', 'scripts.run.run_ci_pipeline']


def test_normalize_sync_back_rejects_unknown_mode():
    with pytest.raises(ValueError, match='Invalid --sync-back'):
        run_docker_shadow_exec._normalize_sync_back('invalid')  # noqa: SLF001


def test_snapshot_paths_include_manifest_event_log_and_skip_git_locks(monkeypatch, tmp_path: Path):
    manifest_rel = 'var/tools/autonomous/cache/pre-commit-changed-files.txt'
    manifest_path = (
        tmp_path / 'var' / 'tools' / 'autonomous' / 'cache' / 'pre-commit-changed-files.txt'
    )
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text('pkg/demo.py\n', encoding='utf-8')
    event_log_rel = 'var/tools/mcp/events.jsonl'
    event_log_path = tmp_path / 'var' / 'tools' / 'mcp' / 'events.jsonl'
    event_log_path.parent.mkdir(parents=True, exist_ok=True)
    event_log_path.write_text('{"event":"mcp_smoke"}\n', encoding='utf-8')

    git_dir = tmp_path / '.git'
    (git_dir / 'hooks').mkdir(parents=True, exist_ok=True)
    (git_dir / 'HEAD').write_text('ref: refs/heads/dev\n', encoding='utf-8')
    (git_dir / 'index').write_text('index\n', encoding='utf-8')
    (git_dir / 'index.lock').write_text('lock\n', encoding='utf-8')
    (git_dir / 'hooks' / 'pre-commit').write_text('#!/bin/sh\n', encoding='utf-8')

    def _fake_git_null_lines(_root, args):  # noqa: ANN001
        if args == ['ls-files', '--cached', '--others', '--exclude-standard', '-z']:
            return ['tracked.py', 'untracked.py']
        raise AssertionError(args)

    paths = docker_shadow_materialization._snapshot_paths(
        tmp_path,
        {
            run_docker_shadow_exec.CHANGED_FILES_MANIFEST_ENV: manifest_rel,
            run_docker_shadow_exec.MCP_EVENT_LOG_PATH_ENV: event_log_rel,
        },
        run_git_null_lines_fn=_fake_git_null_lines,
    )

    assert 'tracked.py' in paths
    assert 'untracked.py' in paths
    assert '.git/HEAD' in paths
    assert '.git/index' in paths
    assert '.git/index.lock' not in paths
    assert '.git/hooks/pre-commit' not in paths
    assert manifest_rel in paths
    assert event_log_rel in paths


def test_snapshot_paths_skip_git_objects_when_alternates_are_enabled(
    monkeypatch,
    tmp_path: Path,
):
    git_dir = tmp_path / '.git'
    (git_dir / 'objects' / 'pack').mkdir(parents=True, exist_ok=True)
    (git_dir / 'refs' / 'heads').mkdir(parents=True, exist_ok=True)
    (git_dir / 'HEAD').write_text('ref: refs/heads/dev\n', encoding='utf-8')
    (git_dir / 'index').write_text('index\n', encoding='utf-8')
    (git_dir / 'refs' / 'heads' / 'dev').write_text('abc123\n', encoding='utf-8')
    (git_dir / 'objects' / 'pack' / 'pack-demo.pack').write_text('pack\n', encoding='utf-8')

    paths = docker_shadow_materialization._snapshot_paths(
        tmp_path,
        {},
        run_git_null_lines_fn=lambda *_args: [],
        include_git_objects=False,
    )

    assert '.git/HEAD' in paths
    assert '.git/index' in paths
    assert '.git/refs/heads/dev' in paths
    assert '.git/objects/pack/pack-demo.pack' not in paths


def test_write_git_alternates_file_local_creates_expected_payload(tmp_path: Path):
    shadow_root = tmp_path / 'shadow'
    shadow_root.mkdir(parents=True, exist_ok=True)

    docker_shadow_materialization._write_git_alternates_file_local(
        shadow_root,
        '/workspace/.git/objects',
    )

    alternates = shadow_root / '.git' / 'objects' / 'info' / 'alternates'
    assert alternates.read_text(encoding='utf-8') == '/workspace/.git/objects\n'


def test_shadow_state_round_trip_preserves_docker_cache_fields(tmp_path: Path):
    docker_shadow_materialization._write_shadow_state(
        tmp_path,
        shadow_root='/tmp/shadow-root',
        head='abc123',
        dirty_paths=['packages/demo.py', 'packages/demo.py', 'tests/test_demo.py'],
        docker_container_id='container-123',
        docker_source_objects_dir='/workspace/.git/objects',
        docker_alternates_target='/workspace/.git/objects',
    )

    state = docker_shadow_materialization._load_shadow_state(
        tmp_path,
        shadow_root='/tmp/shadow-root',
    )

    assert state == {
        'schema_version': 2,
        'head': 'abc123',
        'dirty_paths': ['packages/demo.py', 'tests/test_demo.py'],
        'docker_container_id': 'container-123',
        'docker_source_objects_dir': '/workspace/.git/objects',
        'docker_alternates_target': '/workspace/.git/objects',
    }


def test_refresh_git_metadata_paths_uses_minimal_git_contract(tmp_path: Path):
    git_dir = tmp_path / '.git'
    (git_dir / 'refs' / 'heads').mkdir(parents=True, exist_ok=True)
    (git_dir / 'info').mkdir(parents=True, exist_ok=True)
    (git_dir / 'logs').mkdir(parents=True, exist_ok=True)
    (git_dir / 'hooks').mkdir(parents=True, exist_ok=True)
    (git_dir / 'HEAD').write_text('ref: refs/heads/dev\n', encoding='utf-8')
    (git_dir / 'config').write_text('[core]\n', encoding='utf-8')
    (git_dir / 'index').write_text('index\n', encoding='utf-8')
    (git_dir / 'packed-refs').write_text('abc refs/heads/dev\n', encoding='utf-8')
    (git_dir / 'refs' / 'heads' / 'dev').write_text('abc123\n', encoding='utf-8')
    (git_dir / 'info' / 'exclude').write_text('*.pyc\n', encoding='utf-8')
    (git_dir / 'logs' / 'HEAD').write_text('log\n', encoding='utf-8')
    (git_dir / 'FETCH_HEAD').write_text('fetch\n', encoding='utf-8')
    (git_dir / 'hooks' / 'pre-commit').write_text('#!/bin/sh\n', encoding='utf-8')
    (git_dir / 'index.lock').write_text('lock\n', encoding='utf-8')

    paths = docker_shadow_materialization._refresh_git_metadata_paths(tmp_path)

    assert '.git/HEAD' in paths
    assert '.git/config' in paths
    assert '.git/index' in paths
    assert '.git/packed-refs' in paths
    assert '.git/refs/heads/dev' in paths
    assert '.git/info/exclude' in paths
    assert '.git/FETCH_HEAD' not in paths
    assert '.git/logs/HEAD' not in paths
    assert '.git/hooks/pre-commit' not in paths
    assert '.git/index.lock' not in paths


def test_parse_shadow_worktree_delta_status_splits_modified_deleted_and_untracked():
    payload = b' M scripts/run/run_docker_shadow_exec.py\0D  old/obsolete.py\0?? new/untracked.py\0'

    modified, deleted, untracked = (
        docker_shadow_materialization._parse_shadow_worktree_delta_status(payload)
    )

    assert modified == ['scripts/run/run_docker_shadow_exec.py']
    assert deleted == ['old/obsolete.py']
    assert untracked == ['new/untracked.py']


def test_parse_shadow_worktree_delta_status_treats_rename_as_delete_and_copy():
    payload = b'R  old/name.py\0new/name.py\0'

    modified, deleted, untracked = (
        docker_shadow_materialization._parse_shadow_worktree_delta_status(payload)
    )

    assert modified == ['new/name.py']
    assert deleted == ['old/name.py']
    assert untracked == []


def test_collect_shadow_worktree_delta_local_uses_single_status_probe(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_git_capture_bytes(root: Path, args):  # noqa: ANN001
        captured['root'] = root
        captured['args'] = list(args)
        return b' M packages/demo.py\0?? tests/new_demo.py\0'

    monkeypatch.setattr(run_docker_shadow_exec, '_run_git_capture_bytes', _fake_git_capture_bytes)

    modified, deleted, untracked = run_docker_shadow_exec._collect_shadow_worktree_delta_local(  # noqa: SLF001
        tmp_path
    )

    assert captured['root'] == tmp_path
    assert captured['args'] == ['status', '--porcelain=v1', '-z', '--untracked-files=all']
    assert modified == ['packages/demo.py']
    assert deleted == []
    assert untracked == ['tests/new_demo.py']


def test_materialize_shadow_local_reuses_source_git_objects(monkeypatch, tmp_path: Path):
    source_root = tmp_path / 'source'
    shadow_root = tmp_path / 'shadow'
    source_root.mkdir(parents=True, exist_ok=True)
    captured = {}

    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_reset_shadow_root_local',
        lambda path: path.mkdir(parents=True, exist_ok=True),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_resolve_git_objects_dir_local',
        lambda _root, **_kwargs: '/workspace/.git/objects',
    )

    def _fake_snapshot_paths(root: Path, env, *, run_git_null_lines_fn, include_git_objects):  # noqa: ANN001
        captured['snapshot_root'] = root
        captured['snapshot_env'] = dict(env)
        captured['include_git_objects'] = include_git_objects
        _ = run_git_null_lines_fn
        return ['tracked.py', '.git/HEAD']

    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_snapshot_paths',
        _fake_snapshot_paths,
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_copy_snapshot_paths_local',
        lambda source_root, shadow_root, rel_paths: captured.update(
            {
                'copy_root': source_root,
                'copy_shadow': shadow_root,
                'stream_paths': list(rel_paths),
            }
        ),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_write_git_alternates_file_local',
        lambda root, objects_dir: captured.setdefault('alternates', (root, objects_dir)),
    )

    run_docker_shadow_exec._materialize_shadow_local(  # noqa: SLF001
        source_root,
        shadow_root,
        {'EXTRA': '1'},
    )

    assert captured['snapshot_root'] == source_root
    assert captured['include_git_objects'] is False
    assert captured['copy_root'] == source_root
    assert captured['copy_shadow'] == shadow_root
    assert captured['stream_paths'] == ['tracked.py', '.git/HEAD']
    assert captured['alternates'] == (shadow_root, '/workspace/.git/objects')


def test_materialize_shadow_local_falls_back_to_copying_git_objects(monkeypatch, tmp_path: Path):
    source_root = tmp_path / 'source'
    shadow_root = tmp_path / 'shadow'
    source_root.mkdir(parents=True, exist_ok=True)
    captured = {}

    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_reset_shadow_root_local',
        lambda path: path.mkdir(parents=True, exist_ok=True),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_resolve_git_objects_dir_local',
        lambda _root, **_kwargs: None,
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_snapshot_paths',
        lambda _root, _env, *, run_git_null_lines_fn, include_git_objects: (
            captured.__setitem__('include_git_objects', include_git_objects) or ['tracked.py']
        ),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_copy_snapshot_paths_local',
        lambda _source_root, _shadow_root, rel_paths: captured.setdefault(
            'copy_paths', list(rel_paths)
        ),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_write_git_alternates_file_local',
        lambda *_args, **_kwargs: captured.setdefault('alternates', True),
    )

    run_docker_shadow_exec._materialize_shadow_local(  # noqa: SLF001
        source_root,
        shadow_root,
        {},
    )

    assert captured['include_git_objects'] is True
    assert captured['copy_paths'] == ['tracked.py']
    assert 'alternates' not in captured


def test_cli_routes_to_container_mode_when_docker_marker(monkeypatch):
    captured = {}

    def _fake_run_container(parsed):  # noqa: ANN001
        captured['service'] = parsed.service
        captured['sync_back'] = parsed.sync_back
        captured['command'] = list(parsed.command)
        captured['env_entries'] = list(parsed.env_entries)
        return 0

    monkeypatch.setenv(run_docker_shadow_exec.DOCKER_GATE_MARKER_ENV, '1')
    monkeypatch.setattr(run_docker_shadow_exec, '_run_container', _fake_run_container)

    runner = CliRunner()
    result = runner.invoke(
        run_docker_shadow_exec.app,
        [
            '--service',
            'gate-dev',
            '--sync-back',
            'none',
            '--env',
            'DI_EFFECT_CHANGED_FILES_MANIFEST=var/tools/autonomous/cache/pre-commit.txt',
            '--',
            'python',
            '-m',
            'scripts.run.run_universal_gate',
        ],
    )

    assert result.exit_code == 0
    assert captured['service'] == 'gate-dev'
    assert captured['sync_back'] == 'none'
    assert captured['command'] == ['python', '-m', 'scripts.run.run_universal_gate']
    assert captured['env_entries'] == [
        'DI_EFFECT_CHANGED_FILES_MANIFEST=var/tools/autonomous/cache/pre-commit.txt'
    ]


def test_resolve_shadow_root_uniques_default_path():
    resolved, ephemeral = run_docker_shadow_exec._resolve_shadow_root(  # noqa: SLF001
        run_docker_shadow_exec.DEFAULT_SHADOW_ROOT
    )

    assert ephemeral is True
    assert resolved.startswith(run_docker_shadow_exec.DEFAULT_SHADOW_ROOT + '-')


def test_resolve_shadow_root_preserves_explicit_path():
    resolved, ephemeral = run_docker_shadow_exec._resolve_shadow_root(  # noqa: SLF001
        '/tmp/custom-shadow'
    )

    assert (resolved, ephemeral) == ('/tmp/custom-shadow', False)


def test_shadow_command_env_host_filters_blocklisted_host_env(tmp_path: Path):
    (tmp_path / 'packages' / 'demo' / 'src').mkdir(parents=True)

    env = run_docker_shadow_exec._shadow_command_env_host(  # noqa: SLF001
        tmp_path,
        {
            'PATH': r'C:\Windows\System32',
            'PYTHONHOME': r'C:\Python312',
            run_docker_shadow_exec.CHANGED_FILES_MANIFEST_ENV: (
                'var/tools/autonomous/cache/pre-push.txt'
            ),
        },
        '/tmp/shadow-root',
    )

    assert 'PATH' not in env
    assert 'PYTHONHOME' not in env
    assert env[run_docker_shadow_exec.CHANGED_FILES_MANIFEST_ENV] == (
        'var/tools/autonomous/cache/pre-push.txt'
    )
    assert env['AUTONOMY_REPO_ROOT'] == '/tmp/shadow-root'
    assert env['PYTHONPATH'] == '/tmp/shadow-root:/tmp/shadow-root/packages/demo/src'
    assert env['PYTHONPYCACHEPREFIX'].startswith('/tmp/shadow-root/var/cache/pycache/')


def test_shadow_command_env_local_uses_shadow_root_pythonpath(tmp_path: Path):
    shadow_root = tmp_path / 'shadow'
    (shadow_root / 'packages' / 'demo' / 'src').mkdir(parents=True)

    env = run_docker_shadow_exec._shadow_command_env_local(  # noqa: SLF001
        {},
        shadow_root,
    )

    assert env['AUTONOMY_REPO_ROOT'] == str(shadow_root)
    assert env['PYTHONPATH'] == run_docker_shadow_exec.build_pythonpath(shadow_root)  # noqa: SLF001


def test_run_shadow_command_host_uses_direct_exec_workdir(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_shadow_command_env_host',
        lambda _root, _env, _shadow_root: {'PYTHONPATH': '/tmp/shadow-root'},
    )
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_host_exec_command',
        lambda _root, *, service, command, env=None, container_id='', stdin_open=False, workdir='': (
            captured.update(
                {
                    'service': service,
                    'command': list(command),
                    'env': dict(env or {}),
                    'container_id': container_id,
                    'stdin_open': stdin_open,
                    'workdir': workdir,
                }
            )
            or ['docker', 'exec']
        ),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_run_process',
        lambda command, *, cwd, **_kwargs: (
            captured.update({'process_command': list(command), 'cwd': cwd})
            or SimpleNamespace(returncode=0)
        ),
    )

    exit_code = run_docker_shadow_exec._run_shadow_command_host(  # noqa: SLF001
        tmp_path,
        service='gate-dev',
        shadow_root='/tmp/shadow-root',
        command=['python', '-m', 'scripts.run.run_universal_gate'],
        env={},
        container_id='container-123',
    )

    assert exit_code == 0
    assert captured['command'] == ['python', '-m', 'scripts.run.run_universal_gate']
    assert captured['workdir'] == '/tmp/shadow-root'
    assert captured['container_id'] == 'container-123'
    assert captured['process_command'] == ['docker', 'exec']
    assert captured['cwd'] == tmp_path


def test_run_shadow_git_capture_bytes_uses_direct_git_workdir(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_host_exec_command',
        lambda _root, *, service, command, env=None, container_id='', stdin_open=False, workdir='': (
            captured.update(
                {
                    'service': service,
                    'command': list(command),
                    'env': env,
                    'container_id': container_id,
                    'stdin_open': stdin_open,
                    'workdir': workdir,
                }
            )
            or ['docker', 'exec']
        ),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_run_capture',
        lambda command, *, cwd, env=None: (
            captured.update({'process_command': list(command), 'cwd': cwd, 'process_env': env})
            or (0, b'status-payload', b'')
        ),
    )

    payload = run_docker_shadow_exec._run_shadow_git_capture_bytes(  # noqa: SLF001
        tmp_path,
        service='gate-dev',
        shadow_root='/tmp/shadow-root',
        args=['status', '--short'],
        container_id='container-123',
    )

    assert payload == b'status-payload'
    assert captured['command'] == ['git', 'status', '--short']
    assert captured['workdir'] == '/tmp/shadow-root'
    assert captured['env'] is None
    assert captured['container_id'] == 'container-123'
    assert captured['cwd'] == tmp_path
    assert captured['process_env'] is None


def test_validate_parsed_modes_requires_explicit_shadow_root_for_reuse():
    with pytest.raises(ValueError, match='explicit --shadow-root'):
        run_docker_shadow_exec._validate_parsed_modes(  # noqa: SLF001
            type(
                'Parsed',
                (),
                {
                    'prepare_only': False,
                    'cleanup_only': False,
                    'reuse_shadow_root': True,
                    'shadow_root': run_docker_shadow_exec.DEFAULT_SHADOW_ROOT,
                    'command': ['python', '-m', 'scripts.run.run_universal_gate'],
                },
            )()
        )


def test_run_host_prepare_only_materializes_without_command(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(run_docker_shadow_exec, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_docker_shadow_exec, '_parse_env_entries', lambda _entries: {})
    monkeypatch.setattr(run_docker_shadow_exec, '_resolve_gate_container_id', lambda *_args: '')
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_store_shadow_state',
        lambda *_args, **_kwargs: captured.setdefault('state', True),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_materialize_shadow_host',
        lambda _root, _service, shadow_root, _env: captured.setdefault('materialize', shadow_root),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_run_shadow_command_host',
        lambda *_args, **_kwargs: captured.setdefault('run', True),
    )

    exit_code = run_docker_shadow_exec._run_host(  # noqa: SLF001
        type(
            'Parsed',
            (),
            {
                'service': 'gate-dev',
                'shadow_root': '/tmp/shared-shadow',
                'sync_back': run_docker_shadow_exec.SYNC_BACK_NONE,
                'prepare_only': True,
                'cleanup_only': False,
                'reuse_shadow_root': False,
                'env_entries': [],
                'command': [],
            },
        )()
    )

    assert exit_code == 0
    assert captured['materialize'] == '/tmp/shared-shadow'
    assert 'run' not in captured


def test_run_host_reuse_shadow_root_skips_materialize(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(run_docker_shadow_exec, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_docker_shadow_exec, '_parse_env_entries', lambda _entries: {})
    monkeypatch.setattr(run_docker_shadow_exec, '_resolve_gate_container_id', lambda *_args: '')
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_store_shadow_state',
        lambda *_args, **_kwargs: captured.setdefault('state', True),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_materialize_shadow_host',
        lambda *_args, **_kwargs: captured.setdefault('materialize', True),
    )

    def _fake_run_shadow_command_host(_root, *, service, shadow_root, command, env, **_kwargs):  # noqa: ANN001
        captured['run'] = (service, shadow_root, list(command), dict(env))
        return 0

    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_run_shadow_command_host',
        _fake_run_shadow_command_host,
    )

    exit_code = run_docker_shadow_exec._run_host(  # noqa: SLF001
        type(
            'Parsed',
            (),
            {
                'service': 'gate-dev',
                'shadow_root': '/tmp/shared-shadow',
                'sync_back': run_docker_shadow_exec.SYNC_BACK_NONE,
                'prepare_only': False,
                'cleanup_only': False,
                'reuse_shadow_root': True,
                'env_entries': [],
                'command': ['python', '-m', 'scripts.run.run_universal_gate'],
            },
        )()
    )

    assert exit_code == 0
    assert 'materialize' not in captured
    assert captured['run'][1] == '/tmp/shared-shadow'


def test_run_host_uses_ephemeral_shadow_root_for_default(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(run_docker_shadow_exec, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_docker_shadow_exec, '_parse_env_entries', lambda _entries: {})
    monkeypatch.setattr(run_docker_shadow_exec, '_resolve_gate_container_id', lambda *_args: '')
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_materialize_shadow_host',
        lambda _root, _service, shadow_root, _env: captured.setdefault('materialize', shadow_root),
    )

    def _fake_run_shadow_command_host(_root, *, service, shadow_root, command, env, **_kwargs):  # noqa: ANN001
        captured['run'] = (service, shadow_root, list(command), dict(env))
        return 0

    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_run_shadow_command_host',
        _fake_run_shadow_command_host,
    )
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_remove_shadow_root_host',
        lambda _root, _service, shadow_root: captured.setdefault('cleanup', shadow_root),
    )

    exit_code = run_docker_shadow_exec._run_host(  # noqa: SLF001
        type(
            'Parsed',
            (),
            {
                'service': 'gate-dev',
                'shadow_root': run_docker_shadow_exec.DEFAULT_SHADOW_ROOT,
                'sync_back': run_docker_shadow_exec.SYNC_BACK_NONE,
                'prepare_only': False,
                'cleanup_only': False,
                'reuse_shadow_root': False,
                'env_entries': [],
                'command': ['python', '-m', 'scripts.run.run_universal_gate'],
            },
        )()
    )

    assert exit_code == 0
    assert captured['materialize'].startswith(run_docker_shadow_exec.DEFAULT_SHADOW_ROOT + '-')
    assert captured['run'][1] == captured['materialize']
    assert captured['cleanup'] == captured['materialize']


def test_collect_shadow_worktree_delta_host_uses_single_status_probe(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run_shadow_git_capture_bytes(root: Path, *, service, shadow_root, args, **_kwargs):  # noqa: ANN001
        captured['root'] = root
        captured['service'] = service
        captured['shadow_root'] = shadow_root
        captured['args'] = list(args)
        return b' D docs/old.md\0?? docs/new.md\0'

    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_run_shadow_git_capture_bytes',
        _fake_run_shadow_git_capture_bytes,
    )

    modified, deleted, untracked = run_docker_shadow_exec._collect_shadow_worktree_delta_host(  # noqa: SLF001
        tmp_path,
        service='gate-dev',
        shadow_root='/tmp/shadow-root',
    )

    assert captured == {
        'root': tmp_path,
        'service': 'gate-dev',
        'shadow_root': '/tmp/shadow-root',
        'args': ['status', '--porcelain=v1', '-z', '--untracked-files=all'],
    }
    assert modified == []
    assert deleted == ['docs/old.md']
    assert untracked == ['docs/new.md']


def test_materialize_shadow_host_reuses_source_git_objects(monkeypatch, tmp_path: Path):
    captured = {}

    monkeypatch.setattr(run_docker_shadow_exec, '_reset_shadow_root_host', lambda *_args: None)
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_resolve_git_objects_dir_host',
        lambda _root, *, service, **_kwargs: '/workspace/.git/objects',
    )

    def _fake_snapshot_paths(root: Path, env, *, run_git_null_lines_fn, include_git_objects):  # noqa: ANN001
        captured['snapshot_root'] = root
        captured['snapshot_env'] = dict(env)
        captured['include_git_objects'] = include_git_objects
        _ = run_git_null_lines_fn
        return ['tracked.py', '.git/HEAD']

    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_snapshot_paths',
        _fake_snapshot_paths,
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_copy_snapshot_paths_host',
        lambda source_root, *, extract_command, cwd, rel_paths: captured.update(
            {
                'copy_root': source_root,
                'extract_command': list(extract_command),
                'copy_cwd': cwd,
                'copy_paths': list(rel_paths),
            }
        ),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_write_git_alternates_file_host',
        lambda root, *, service, shadow_root, source_objects_dir, **_kwargs: captured.setdefault(
            'alternates',
            (root, service, shadow_root, source_objects_dir),
        ),
    )

    source_objects_dir = run_docker_shadow_exec._materialize_shadow_host(  # noqa: SLF001
        tmp_path,
        'gate-dev',
        '/tmp/shadow-root',
        {'EXTRA': '1'},
    )

    assert source_objects_dir == '/workspace/.git/objects'
    assert captured['snapshot_root'] == tmp_path
    assert captured['include_git_objects'] is False
    assert captured['copy_root'] == tmp_path
    assert captured['copy_cwd'] == tmp_path
    assert captured['copy_paths'] == ['tracked.py', '.git/HEAD']
    assert captured['alternates'] == (
        tmp_path,
        'gate-dev',
        '/tmp/shadow-root',
        '/workspace/.git/objects',
    )


def test_refresh_shadow_host_uses_cached_objects_dir_and_skips_alternates_rewrite(
    monkeypatch,
    tmp_path: Path,
):
    captured = {}
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_should_refresh_shadow_root',
        lambda *_args, **_kwargs: (True, 'abc123', ['pkg/demo.py'], [], []),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_load_shadow_state',
        lambda *_args, **_kwargs: {
            'docker_container_id': 'container-123',
            'docker_source_objects_dir': '/workspace/.git/objects',
            'docker_alternates_target': '/workspace/.git/objects',
        },
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_resolve_git_objects_dir_host',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected resolve')),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_refresh_git_metadata_paths',
        lambda _root, *, include_objects: (
            captured.setdefault('include_objects', include_objects) or ['.git/index']
        ),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_extra_snapshot_paths',
        lambda *_args, **_kwargs: [],
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_copy_snapshot_paths_host',
        lambda _root, *, extract_command, cwd, rel_paths: captured.update(
            {
                'extract_command': list(extract_command),
                'copy_cwd': cwd,
                'rel_paths': list(rel_paths),
            }
        ),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_write_git_alternates_file_host',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected alternates')),
    )

    source_objects_dir = run_docker_shadow_exec._refresh_shadow_host(  # noqa: SLF001
        tmp_path,
        'gate-dev',
        '/tmp/shadow-root',
        {},
        container_id='container-123',
    )

    assert source_objects_dir == '/workspace/.git/objects'
    assert captured['include_objects'] is False
    assert captured['rel_paths'] == ['pkg/demo.py', '.git/index']


def test_materialize_shadow_host_passes_container_id_to_core(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_materialize(_root, _service, _shadow_root, _env, **kwargs):  # noqa: ANN001
        captured['container_id'] = kwargs.get('container_id')
        captured['repo_root_in_container'] = kwargs.get('repo_root_in_container')
        return '/workspace/.git/objects'

    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_materialize_shadow_host',
        _fake_materialize,
    )

    source_objects_dir = run_docker_shadow_exec._materialize_shadow_host(  # noqa: SLF001
        tmp_path,
        'gate-dev',
        '/tmp/shadow-root',
        {},
        container_id='container-123',
    )

    assert source_objects_dir == '/workspace/.git/objects'
    assert captured['container_id'] == 'container-123'
    assert captured['repo_root_in_container'] == run_docker_shadow_exec.CONTAINER_REPO_ROOT


def test_refresh_shadow_host_passes_container_id_to_core(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_refresh(_root, _service, _shadow_root, _env, **kwargs):  # noqa: ANN001
        captured['container_id'] = kwargs.get('container_id')
        captured['repo_root_in_container'] = kwargs.get('repo_root_in_container')
        return '/workspace/.git/objects'

    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_refresh_shadow_host',
        _fake_refresh,
    )

    source_objects_dir = run_docker_shadow_exec._refresh_shadow_host(  # noqa: SLF001
        tmp_path,
        'gate-dev',
        '/tmp/shadow-root',
        {},
        container_id='container-123',
    )

    assert source_objects_dir == '/workspace/.git/objects'
    assert captured['container_id'] == 'container-123'
    assert captured['repo_root_in_container'] == run_docker_shadow_exec.CONTAINER_REPO_ROOT


def test_ensure_shadow_host_ready_materializes_when_refresh_not_possible(
    monkeypatch,
    tmp_path: Path,
):
    captured = {}
    monkeypatch.setattr(
        run_docker_shadow_exec, '_refresh_shadow_host', lambda *_args, **_kwargs: None
    )

    def _fake_materialize_shadow_host(_root, _service, shadow_root, _env, **_kwargs):  # noqa: ANN001
        captured['materialize'] = shadow_root
        return '/workspace/.git/objects'

    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_materialize_shadow_host',
        _fake_materialize_shadow_host,
    )

    source_objects_dir = run_docker_shadow_exec._ensure_shadow_host_ready(  # noqa: SLF001
        tmp_path,
        service='gate-dev',
        shadow_root='/tmp/shadow-root',
        env={},
        reuse_shadow_root=False,
        refresh_shadow_root=True,
        container_id='container-123',
    )

    assert source_objects_dir == '/workspace/.git/objects'
    assert captured['materialize'] == '/tmp/shadow-root'


def test_ensure_shadow_host_ready_falls_back_when_refresh_errors(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_refresh_shadow_host',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError('broken refresh')),
    )
    monkeypatch.setattr(
        run_docker_shadow_exec.docker_shadow_materialization,
        '_delete_shadow_state',
        lambda _root, *, shadow_root: captured.setdefault('deleted_state', shadow_root),
    )

    def _fake_materialize_shadow_host(_root, _service, shadow_root, _env, **_kwargs):  # noqa: ANN001
        captured['materialize'] = shadow_root
        return '/workspace/.git/objects'

    monkeypatch.setattr(
        run_docker_shadow_exec,
        '_materialize_shadow_host',
        _fake_materialize_shadow_host,
    )

    source_objects_dir = run_docker_shadow_exec._ensure_shadow_host_ready(  # noqa: SLF001
        tmp_path,
        service='gate-dev',
        shadow_root='/tmp/shadow-root',
        env={},
        reuse_shadow_root=False,
        refresh_shadow_root=True,
        container_id='container-123',
    )

    assert source_objects_dir == '/workspace/.git/objects'
    assert captured['deleted_state'] == '/tmp/shadow-root'
    assert captured['materialize'] == '/tmp/shadow-root'
