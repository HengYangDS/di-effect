"""Tests for scripts.run.docker_shadow_transfer helpers."""

# ============================================================================
# Imports
# ============================================================================

import io
from pathlib import Path

from scripts.run import docker_shadow_transfer

# ============================================================================
# Helpers
# ============================================================================


class _PipeProcess:
    """Minimal subprocess stub for transfer-path tests."""

    def __init__(self, *, stdout=None, stdin=None, stderr=None, returncode=0):
        self.stdout = stdout
        self.stdin = stdin
        self.stderr = stderr if stderr is not None else io.BytesIO()
        self.returncode = returncode

    def wait(self):  # noqa: ANN201
        return self.returncode


# ============================================================================
# Tests
# ============================================================================


def test_copy_snapshot_paths_local_uses_native_tar_fast_path(monkeypatch, tmp_path: Path):
    source_root = tmp_path / 'source'
    shadow_root = tmp_path / 'shadow'
    source_root.mkdir(parents=True, exist_ok=True)
    shadow_root.mkdir(parents=True, exist_ok=True)
    captured = {}

    monkeypatch.setattr(
        docker_shadow_transfer,
        '_try_copy_snapshot_paths_via_native_tar',
        lambda source_root, *, extract_command, cwd, rel_paths: (
            captured.update(
                {
                    'source_root': source_root,
                    'extract_command': list(extract_command),
                    'cwd': cwd,
                    'rel_paths': list(rel_paths),
                }
            )
            or True
        ),
    )
    monkeypatch.setattr(
        docker_shadow_transfer.subprocess,
        'Popen',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected fallback')),
    )

    docker_shadow_transfer._copy_snapshot_paths_local(
        source_root,
        shadow_root,
        ['tracked.py'],
    )

    assert captured == {
        'source_root': source_root,
        'extract_command': ['tar', '-xf', '-', '-C', str(shadow_root)],
        'cwd': None,
        'rel_paths': ['tracked.py'],
    }


def test_copy_snapshot_paths_local_falls_back_to_python_tar(monkeypatch, tmp_path: Path):
    source_root = tmp_path / 'source'
    shadow_root = tmp_path / 'shadow'
    source_root.mkdir(parents=True, exist_ok=True)
    shadow_root.mkdir(parents=True, exist_ok=True)
    captured = {}

    monkeypatch.setattr(
        docker_shadow_transfer,
        '_try_copy_snapshot_paths_via_native_tar',
        lambda *_args, **_kwargs: False,
    )
    monkeypatch.setattr(
        docker_shadow_transfer,
        '_stream_snapshot_tar',
        lambda source_root, rel_paths, sink: (
            captured.update(
                {
                    'source_root': source_root,
                    'rel_paths': list(rel_paths),
                }
            )
            or sink.write(b'archive')
        ),
    )
    monkeypatch.setattr(
        docker_shadow_transfer.subprocess,
        'Popen',
        lambda command, **kwargs: (
            captured.update(
                {
                    'command': list(command),
                    'kwargs': dict(kwargs),
                }
            )
            or _PipeProcess(stdin=io.BytesIO(), stderr=io.BytesIO(), returncode=0)
        ),
    )

    docker_shadow_transfer._copy_snapshot_paths_local(
        source_root,
        shadow_root,
        ['tracked.py'],
    )

    assert captured['source_root'] == source_root
    assert captured['rel_paths'] == ['tracked.py']
    assert captured['command'] == ['tar', '-xf', '-', '-C', str(shadow_root)]


def test_copy_snapshot_paths_host_uses_native_tar_fast_path(monkeypatch, tmp_path: Path):
    source_root = tmp_path / 'source'
    source_root.mkdir(parents=True, exist_ok=True)
    captured = {}

    monkeypatch.setattr(
        docker_shadow_transfer,
        '_try_copy_snapshot_paths_via_native_tar',
        lambda source_root, *, extract_command, cwd, rel_paths: (
            captured.update(
                {
                    'source_root': source_root,
                    'extract_command': list(extract_command),
                    'cwd': cwd,
                    'rel_paths': list(rel_paths),
                }
            )
            or True
        ),
    )
    monkeypatch.setattr(
        docker_shadow_transfer.subprocess,
        'Popen',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected fallback')),
    )

    docker_shadow_transfer._copy_snapshot_paths_host(
        source_root,
        extract_command=['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow'],
        cwd=tmp_path,
        rel_paths=['tracked.py'],
    )

    assert captured == {
        'source_root': source_root,
        'extract_command': ['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow'],
        'cwd': tmp_path,
        'rel_paths': ['tracked.py'],
    }


def test_gzip_extract_command_rewrites_tar_extract_flag():
    result = docker_shadow_transfer._gzip_extract_command(
        ['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow']
    )

    assert result == ['docker', 'exec', 'gate-dev', 'tar', '-xzf', '-', '-C', '/tmp/shadow']


def test_native_extract_variants_skip_gzip_for_small_snapshots():
    variants = docker_shadow_transfer._native_extract_variants(
        ['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow'],
        rel_paths=['tracked.py'],
    )

    assert variants == [
        (False, ['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow'])
    ]


def test_native_extract_variants_prefer_gzip_for_large_snapshots():
    variants = docker_shadow_transfer._native_extract_variants(
        ['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow'],
        rel_paths=['tracked.py'] * docker_shadow_transfer._NATIVE_TAR_GZIP_MIN_PATHS,
    )

    assert variants == [
        (True, ['docker', 'exec', 'gate-dev', 'tar', '-xzf', '-', '-C', '/tmp/shadow']),
        (False, ['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow']),
    ]


def test_try_copy_snapshot_paths_via_native_tar_falls_back_when_archive_fails(
    monkeypatch,
    tmp_path: Path,
):
    source_root = tmp_path / 'source'
    source_root.mkdir(parents=True, exist_ok=True)
    file_list_path = tmp_path / 'paths.txt'
    file_list_path.write_text('tracked.py\n', encoding='utf-8')
    calls = []

    monkeypatch.setattr(
        docker_shadow_transfer,
        '_write_native_snapshot_file_list',
        lambda _rel_paths: str(file_list_path),
    )

    def _fake_popen(command, **kwargs):  # noqa: ANN001
        calls.append((list(command), dict(kwargs)))
        if len(calls) in {1, 3}:
            return _PipeProcess(
                stdout=io.BytesIO(b''),
                stderr=io.BytesIO(b'archive failed'),
                returncode=1,
            )
        return _PipeProcess(stderr=io.BytesIO(b'failed'), returncode=1)

    monkeypatch.setattr(docker_shadow_transfer.subprocess, 'Popen', _fake_popen)

    copied = docker_shadow_transfer._try_copy_snapshot_paths_via_native_tar(
        source_root,
        extract_command=['tar', '-xf', '-', '-C', str(tmp_path / 'shadow')],
        cwd=None,
        rel_paths=['tracked.py'],
    )

    assert copied is False
    assert not file_list_path.exists()
    assert calls[0][0][:3] == ['tar', '-c', '-f']
    assert not any(command[:4] == ['tar', '-c', '-z', '-f'] for command, _kwargs in calls)


def test_try_copy_snapshot_paths_via_native_tar_falls_back_from_gzip_to_plain_extract(
    monkeypatch,
    tmp_path: Path,
):
    source_root = tmp_path / 'source'
    source_root.mkdir(parents=True, exist_ok=True)
    file_list_path = tmp_path / 'paths.txt'
    file_list_path.write_text('tracked.py\n', encoding='utf-8')
    calls = []

    monkeypatch.setattr(
        docker_shadow_transfer,
        '_write_native_snapshot_file_list',
        lambda _rel_paths: str(file_list_path),
    )

    def _fake_popen(command, **kwargs):  # noqa: ANN001
        calls.append((list(command), dict(kwargs)))
        if len(calls) in {1, 3}:
            return _PipeProcess(
                stdout=io.BytesIO(b'archive'),
                stderr=io.BytesIO(),
                returncode=0,
            )
        if len(calls) == 2:
            return _PipeProcess(stderr=io.BytesIO(b'extract failed'), returncode=1)
        return _PipeProcess(stderr=io.BytesIO(), returncode=0)

    monkeypatch.setattr(docker_shadow_transfer.subprocess, 'Popen', _fake_popen)

    copied = docker_shadow_transfer._try_copy_snapshot_paths_via_native_tar(
        source_root,
        extract_command=['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow'],
        cwd=tmp_path,
        rel_paths=['tracked.py'] * docker_shadow_transfer._NATIVE_TAR_GZIP_MIN_PATHS,
    )

    assert copied is True
    assert not file_list_path.exists()
    assert calls[0][0][:4] == ['tar', '-c', '-z', '-f']
    assert calls[1][0][4] == '-xzf'
    assert calls[2][0][:3] == ['tar', '-c', '-f']
    assert calls[3][0][4] == '-xf'


def test_try_copy_snapshot_paths_via_native_tar_returns_false_after_all_variants_fail(
    monkeypatch,
    tmp_path: Path,
):
    source_root = tmp_path / 'source'
    source_root.mkdir(parents=True, exist_ok=True)
    file_list_path = tmp_path / 'paths.txt'
    file_list_path.write_text('tracked.py\n', encoding='utf-8')

    monkeypatch.setattr(
        docker_shadow_transfer,
        '_write_native_snapshot_file_list',
        lambda _rel_paths: str(file_list_path),
    )
    monkeypatch.setattr(
        docker_shadow_transfer.subprocess,
        'Popen',
        lambda command, **kwargs: _PipeProcess(
            stdout=io.BytesIO(b'archive') if command[:1] == ['tar'] else None,
            stderr=io.BytesIO(b'failed'),
            returncode=1,
        ),
    )

    copied = docker_shadow_transfer._try_copy_snapshot_paths_via_native_tar(
        source_root,
        extract_command=['docker', 'exec', 'gate-dev', 'tar', '-xf', '-', '-C', '/tmp/shadow'],
        cwd=tmp_path,
        rel_paths=['tracked.py'] * docker_shadow_transfer._NATIVE_TAR_GZIP_MIN_PATHS,
    )

    assert copied is False
    assert not file_list_path.exists()
