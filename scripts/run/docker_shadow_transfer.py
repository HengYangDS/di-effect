"""Shadow workspace tar transfer helpers.

Responsibility: stream snapshot archives between host and shadow roots safely.
Usage: imported by `scripts.run.docker_shadow_materialization` and `scripts.run.run_docker_shadow_exec`.
Boundary: file-transfer primitives only; callers provide repo paths and process commands.
"""

# ============================================================================
# Imports
# ============================================================================

import io
import os
import shutil
import subprocess
import tarfile
import tempfile
from contextlib import suppress
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.process.commands import decode_external_text

# ============================================================================
# Helpers
# ============================================================================

_NATIVE_TAR_GZIP_MIN_PATHS = 128


def _normalize_rel_paths(paths: Sequence[str]) -> List[str]:
    """Return one normalized repo-relative path list without empty entries."""
    return [str(path or '').strip().replace('\\', '/') for path in paths if str(path or '').strip()]


def _stream_snapshot_tar(
    source_root: Path,
    rel_paths: Sequence[str],
    sink,
) -> None:
    """Write the selected repo snapshot into one tar stream.

    Args:
        source_root (Path): Source repo root.
        rel_paths (Sequence[str]): Repo-relative paths to archive.
        sink: Writable binary stream receiving tar output.
    """
    with tarfile.open(fileobj=sink, mode='w|') as archive:
        for rel in rel_paths:
            path = source_root / rel
            if not os.path.lexists(str(path)):
                continue
            archive.add(str(path), arcname=rel, recursive=False)


def _native_snapshot_tar_available(rel_paths: Sequence[str]) -> bool:
    """Return whether one native tar fast path can safely archive the provided paths."""
    if shutil.which('tar') is None:
        return False
    return not any('\n' in path or '\r' in path for path in rel_paths)


def _native_snapshot_tar_command(
    source_root: Path,
    *,
    file_list_path: str,
    compress: bool,
) -> List[str]:
    """Build one native tar archive command for the selected source-root path list."""
    return [
        'tar',
        '-c',
        *(['-z'] if compress else []),
        '-f',
        '-',
        '-C',
        str(source_root),
        '-T',
        str(file_list_path),
    ]


def _gzip_extract_command(extract_command: Sequence[str]) -> Optional[List[str]]:
    """Return one gzip-enabled tar extract command when the input command shape is recognized."""
    command = list(extract_command)
    for index, token in enumerate(command):
        if token != '-xf':
            continue
        command[index] = '-xzf'
        return command
    return None


def _write_native_snapshot_file_list(rel_paths: Sequence[str]) -> Optional[str]:
    """Persist one temporary native-tar file list and return its path."""
    normalized = _normalize_rel_paths(rel_paths)
    if not normalized or not _native_snapshot_tar_available(normalized):
        return None
    handle, file_list_path = tempfile.mkstemp(prefix='di-shadow-paths-', suffix='.txt')
    os.close(handle)
    write_text(Path(file_list_path), '\n'.join(normalized) + '\n', encoding='utf-8')
    return str(file_list_path)


def _native_extract_variants(
    extract_command: Sequence[str],
    *,
    rel_paths: Sequence[str],
) -> List[tuple]:
    """Return ordered native extract variants for one snapshot transfer."""
    variants = []
    gzip_extract_command = _gzip_extract_command(extract_command)
    if gzip_extract_command is not None and len(rel_paths) >= _NATIVE_TAR_GZIP_MIN_PATHS:
        variants.append((True, gzip_extract_command))
    variants.append((False, list(extract_command)))
    return variants


def _try_copy_snapshot_paths_via_native_tar(
    source_root: Path,
    *,
    extract_command: Sequence[str],
    cwd: Optional[Path],
    rel_paths: Sequence[str],
) -> bool:
    """Stream one snapshot archive through native tar when available.

    Returns `True` on success, `False` when callers should fall back to the Python tar path.
    """
    file_list_path = _write_native_snapshot_file_list(rel_paths)
    if not file_list_path:
        return False
    archive_process = None
    extract_process = None
    try:
        for compress, current_extract_command in _native_extract_variants(
            extract_command,
            rel_paths=rel_paths,
        ):
            archive_process = subprocess.Popen(  # noqa: S603
                _native_snapshot_tar_command(
                    source_root,
                    file_list_path=file_list_path,
                    compress=compress,
                ),
                cwd=str(source_root),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if archive_process.stdout is None:
                return False
            extract_process = subprocess.Popen(  # noqa: S603
                current_extract_command,
                cwd=str(cwd) if cwd is not None else None,
                stdin=archive_process.stdout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            archive_process.stdout.close()
            _ = bytes(extract_process.stderr.read() if extract_process.stderr is not None else b'')
            extract_code = extract_process.wait()
            _ = bytes(archive_process.stderr.read() if archive_process.stderr is not None else b'')
            archive_code = archive_process.wait()
            if archive_code == 0 and extract_code == 0:
                return True
            archive_process = None
            extract_process = None
        return False
    except OSError:
        return False
    finally:
        if extract_process is not None and extract_process.stdin is not None:
            extract_process.stdin.close()
        if archive_process is not None and archive_process.stdout is not None:
            archive_process.stdout.close()
        with suppress(FileNotFoundError):
            Path(file_list_path).unlink()


def _copy_snapshot_paths_local(
    source_root: Path,
    shadow_root: Path,
    rel_paths: Sequence[str],
) -> None:
    """Copy selected repo-relative paths into one existing local shadow root.

    Args:
        source_root (Path): Source repo root.
        shadow_root (Path): Existing local shadow root.
        rel_paths (Sequence[str]): Repo-relative paths to copy.
    """
    if not rel_paths:
        return
    if _try_copy_snapshot_paths_via_native_tar(
        source_root,
        extract_command=['tar', '-xf', '-', '-C', str(shadow_root)],
        cwd=None,
        rel_paths=rel_paths,
    ):
        return
    process = subprocess.Popen(  # noqa: S603
        ['tar', '-xf', '-', '-C', str(shadow_root)],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    if process.stdin is None:
        raise RuntimeError('Expected stdin pipe for local shadow tar extraction.')
    try:
        _stream_snapshot_tar(source_root, rel_paths, process.stdin)
    finally:
        process.stdin.close()
    stderr = bytes(process.stderr.read() if process.stderr is not None else b'')
    code = process.wait()
    if code != 0:
        message = 'Failed to copy local shadow snapshot paths: {0}'.format(
            decode_external_text(stderr).strip()
        )
        raise RuntimeError(message)


def _copy_snapshot_paths_host(
    source_root: Path,
    *,
    extract_command: Sequence[str],
    cwd: Path,
    rel_paths: Sequence[str],
) -> None:
    """Copy selected repo-relative paths into one existing docker shadow root.

    Args:
        source_root (Path): Source repo root on the host.
        extract_command (Sequence[str]): Host-side command that extracts the tar stream.
        cwd (Path): Working directory for the host-side extract command.
        rel_paths (Sequence[str]): Repo-relative paths to copy.
    """
    if not rel_paths:
        return
    if _try_copy_snapshot_paths_via_native_tar(
        source_root,
        extract_command=extract_command,
        cwd=cwd,
        rel_paths=rel_paths,
    ):
        return
    process = subprocess.Popen(  # noqa: S603
        list(extract_command),
        cwd=str(cwd),
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    if process.stdin is None:
        raise RuntimeError('Expected stdin pipe for docker shadow tar extraction.')
    try:
        _stream_snapshot_tar(source_root, rel_paths, process.stdin)
    finally:
        process.stdin.close()
    stderr = bytes(process.stderr.read() if process.stderr is not None else b'')
    code = process.wait()
    if code != 0:
        message = 'Failed to copy docker shadow snapshot paths: {0}'.format(
            decode_external_text(stderr).strip()
        )
        raise RuntimeError(message)


def _copy_shadow_paths_back_local(
    source_root: Path,
    shadow_root: Path,
    paths: Sequence[str],
) -> None:
    """Copy selected shadow paths back onto the container-local source worktree.

    Args:
        source_root (Path): Source repo root.
        shadow_root (Path): Local shadow root.
        paths (Sequence[str]): Repo-relative paths to copy back.
    """
    normalized = _normalize_rel_paths(paths)
    if not normalized:
        return
    payload = io.BytesIO()
    _stream_snapshot_tar(shadow_root, normalized, payload)
    payload.seek(0)
    _extract_tar_stream(payload, source_root)


def _copy_shadow_paths_back_host(
    target_root: Path,
    *,
    archive_command: Sequence[str],
    cwd: Path,
    paths: Sequence[str],
) -> None:
    """Copy selected shadow paths back onto the host worktree.

    Args:
        target_root (Path): Host worktree root receiving the copied paths.
        archive_command (Sequence[str]): Host-side command that emits a tar archive.
        cwd (Path): Working directory for the host-side archive command.
        paths (Sequence[str]): Repo-relative paths to copy back.
    """
    normalized = _normalize_rel_paths(paths)
    if not normalized:
        return
    process = subprocess.Popen(  # noqa: S603
        list(archive_command),
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if process.stdout is None:
        raise RuntimeError('Expected stdout pipe for docker shadow copy-back.')
    try:
        _extract_tar_stream(process.stdout, target_root)
    finally:
        process.stdout.close()
    stderr = bytes(process.stderr.read() if process.stderr is not None else b'')
    code = process.wait()
    if code != 0:
        message = 'Failed to copy shadow files back to host: {0}'.format(
            decode_external_text(stderr).strip()
        )
        raise RuntimeError(message)


def _extract_tar_stream(stream, target_root: Path) -> None:
    """Extract one tar stream into the target root with path validation.

    Args:
        stream: Readable binary tar stream.
        target_root (Path): Extraction root.
    """
    with tarfile.open(fileobj=stream, mode='r|') as archive:
        for member in archive:
            if not member.name:
                continue
            target = (target_root / member.name).resolve()
            try:
                target.relative_to(target_root.resolve())
            except ValueError as err:
                message = 'Refused to extract path outside repo root: {0}'.format(member.name)
                raise RuntimeError(message) from err
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            parent = target.parent
            parent.mkdir(parents=True, exist_ok=True)
            if member.isfile():
                source = archive.extractfile(member)
                if source is None:
                    message = 'Missing tar entry payload for {0}'.format(member.name)
                    raise RuntimeError(message)
                with source, target.open('wb') as handle:
                    shutil.copyfileobj(source, handle)
                continue
            if member.issym():
                try:
                    if os.path.lexists(str(target)):
                        target.unlink()
                    os.symlink(member.linkname, str(target))
                except (AttributeError, NotImplementedError, OSError):
                    continue


def _delete_host_paths(root: Path, paths: Sequence[str]) -> None:
    """Delete one repo-relative path set from the host worktree.

    Args:
        root (Path): Host worktree root.
        paths (Sequence[str]): Repo-relative paths to delete.
    """
    for rel in paths:
        target = root / rel
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(str(target), ignore_errors=True)
            continue
        try:
            if os.path.lexists(str(target)):
                target.unlink()
        except FileNotFoundError:
            continue
