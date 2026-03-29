"""Materialize a local shadow repo for Docker-gated commands and execute inside it.

Responsibility: Keep Docker-backed repo commands off slow bind mounts by running them from a
container-local shadow workspace.
Usage: python -m scripts.run.run_docker_shadow_exec --service gate-dev -- python -m ...
Boundary: Host mode syncs a repo snapshot into the running gate container; container mode syncs
the bind-mounted repo into a local shadow root before re-executing one command there.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import os
import shlex
import shutil
import subprocess
import tarfile
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import resolve_tools_env_file
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.shadow_env import sanitize_shadow_env
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_GATE_SERVICE = 'gate-dev'
DEFAULT_SHADOW_ROOT = '/tmp/di-effect-shadow/repo'
ENTRYPOINT_SCRIPT = '/opt/di-effect/tools/autonomy/scripts/entrypoint.sh'
DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'
DOCKER_SHADOW_ACTIVE_ENV = 'DI_EFFECT_DOCKER_SHADOW_ACTIVE'
CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
MCP_EVENT_LOG_PATH_ENV = 'DI_EFFECT_MCP_EVENT_LOG_PATH'
SYNC_BACK_NONE = 'none'
SYNC_BACK_WORKTREE = 'worktree'
_GIT_HOOKS_PREFIX = '.git/hooks/'
_GIT_LOCK_SUFFIX = '.lock'
_SYNC_ENV_PATHS = (
    CHANGED_FILES_MANIFEST_ENV,
    MCP_EVENT_LOG_PATH_ENV,
)
_STATUS_UNTRACKED_TOKEN = '??'
_STATUS_IGNORED_TOKEN = '!!'
_STATUS_RENAME_MARKERS = frozenset({'R', 'C'})

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run one repo command from a Docker-local shadow workspace.',
    add_completion=False,
    context_settings={
        'allow_extra_args': True,
        'ignore_unknown_options': True,
    },
)

SERVICE_OPTION = typer.Option(
    DEFAULT_GATE_SERVICE,
    '--service',
    help='Compose service name. Defaults to gate-dev.',
)

SHADOW_ROOT_OPTION = typer.Option(
    DEFAULT_SHADOW_ROOT,
    '--shadow-root',
    help='Container-local shadow root path.',
)

SYNC_BACK_OPTION = typer.Option(
    SYNC_BACK_NONE,
    '--sync-back',
    help='Whether to copy shadow worktree edits back to the host repo after execution.',
)

PREPARE_ONLY_OPTION = typer.Option(
    False,
    '--prepare-only',
    help='Materialize one explicit shadow root and exit without running a command.',
)

CLEANUP_ONLY_OPTION = typer.Option(
    False,
    '--cleanup-only',
    help='Remove one explicit shadow root and exit without running a command.',
)

REUSE_SHADOW_ROOT_OPTION = typer.Option(
    False,
    '--reuse-shadow-root',
    help='Reuse one explicit shadow root without re-materializing or cleaning it up.',
)

ENV_OPTION = typer.Option(
    None,
    '--env',
    help='Environment override passed through to the shadow command (KEY=VALUE).',
)


def _normalize_remainder(items: Sequence[str]) -> List[str]:
    """Normalize the passthrough command payload after `--`."""
    tokens = list(items)
    if tokens[:1] == ['--']:
        tokens = tokens[1:]
    return [str(item) for item in tokens if str(item)]


def _normalize_sync_back(value: str) -> str:
    """Return one validated sync-back mode token."""
    token = str(value or '').strip().lower()
    if token in {SYNC_BACK_NONE, SYNC_BACK_WORKTREE}:
        return token
    message = 'Invalid --sync-back "{0}". Expected one of: {1}, {2}.'.format(
        value,
        SYNC_BACK_NONE,
        SYNC_BACK_WORKTREE,
    )
    raise ValueError(message)


def _resolve_shadow_root(raw: str) -> Tuple[str, bool]:
    """Return the effective shadow root path and whether it is ephemeral."""
    token = str(raw or '').strip() or DEFAULT_SHADOW_ROOT
    if token != DEFAULT_SHADOW_ROOT:
        return token, False
    suffix = '{0}-{1}'.format(os.getpid(), time.time_ns())
    return '{0}-{1}'.format(token.rstrip('/'), suffix), True


def _validate_parsed_modes(parsed) -> None:
    """Validate lifecycle flags and command requirements."""
    if parsed.prepare_only and parsed.cleanup_only:
        raise ValueError(
            'run_docker_shadow_exec does not allow both --prepare-only and --cleanup-only.'
        )
    if parsed.reuse_shadow_root and (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError(
            'run_docker_shadow_exec does not allow --reuse-shadow-root with prepare/cleanup modes.'
        )
    requires_explicit_shadow_root = (
        bool(parsed.prepare_only) or bool(parsed.cleanup_only) or bool(parsed.reuse_shadow_root)
    )
    shadow_root = str(parsed.shadow_root or '').strip()
    if requires_explicit_shadow_root and shadow_root == DEFAULT_SHADOW_ROOT:
        raise ValueError(
            'run_docker_shadow_exec requires an explicit --shadow-root for prepare/cleanup/reuse modes.'
        )
    if parsed.command and (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError('run_docker_shadow_exec lifecycle modes do not accept a command after --.')
    if not parsed.command and not (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError('run_docker_shadow_exec requires one command after --.')


@app.command()
def run(
    ctx: typer.Context,
    service: str = SERVICE_OPTION,
    shadow_root: str = SHADOW_ROOT_OPTION,
    sync_back: str = SYNC_BACK_OPTION,
    prepare_only: bool = PREPARE_ONLY_OPTION,
    cleanup_only: bool = CLEANUP_ONLY_OPTION,
    reuse_shadow_root: bool = REUSE_SHADOW_ROOT_OPTION,
    env_entries: Optional[List[str]] = ENV_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one command inside a Docker-local shadow repo."""
    command = _normalize_remainder(list(ctx.args or []))
    parsed = SimpleNamespace(
        service=str(service),
        shadow_root=str(shadow_root),
        sync_back=_normalize_sync_back(sync_back),
        prepare_only=bool(prepare_only),
        cleanup_only=bool(cleanup_only),
        reuse_shadow_root=bool(reuse_shadow_root),
        env_entries=list(env_entries or []),
        command=command,
    )
    apply_cli_options(
        ctx,
        parsed,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    _validate_parsed_modes(parsed)
    if os.environ.get(DOCKER_GATE_MARKER_ENV) == '1':
        return _run_container(parsed)
    return _run_host(parsed)


# ============================================================================
# Helpers
# ============================================================================


def _compose_base_command(root: Path) -> List[str]:
    """Build the canonical docker compose base command for autonomy gates."""
    command = ['docker', 'compose']
    env_file = resolve_tools_env_file(root)
    if env_file is not None:
        command.extend(['--env-file', str(env_file)])
    command.extend(
        [
            '--project-name',
            AUTONOMY_COMPOSE_PROJECT_NAME,
            '-f',
            str((root / AUTONOMY_COMPOSE_REL).resolve()),
        ]
    )
    return command


def _run_process(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
    stdin=None,
    stdout=None,
    stderr=None,
) -> subprocess.CompletedProcess:
    """Run one subprocess without shell expansion."""
    return subprocess.run(  # noqa: S603
        list(command),
        cwd=str(cwd),
        env=env,
        stdin=stdin,
        stdout=stdout,
        stderr=stderr,
        check=False,
    )


def _run_capture(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
) -> Tuple[int, bytes, bytes]:
    """Run one subprocess and return captured binary output."""
    result = _run_process(
        command,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return int(result.returncode), bytes(result.stdout or b''), bytes(result.stderr or b'')


def _run_git_capture_bytes(root: Path, args: Sequence[str]) -> bytes:
    """Run one git command and return captured binary stdout."""
    code, stdout, stderr = _run_capture(['git', *args], cwd=root)
    if code != 0:
        message = 'git command failed ({0}): {1}'.format(
            code,
            stderr.decode('utf-8', errors='replace').strip(),
        )
        raise RuntimeError(message)
    return stdout


def _run_git_null_lines(root: Path, args: Sequence[str]) -> List[str]:
    """Run one git command that emits NUL-delimited relative paths."""
    return _split_null_lines(_run_git_capture_bytes(root, args))


def _split_null_lines(payload: bytes) -> List[str]:
    """Return stable decoded lines from one NUL-delimited byte payload."""
    items: List[str] = []
    seen = set()
    for raw in payload.split(b'\0'):
        if not raw:
            continue
        token = raw.decode('utf-8', errors='replace').strip().replace('\\', '/')
        if not token or token in seen:
            continue
        seen.add(token)
        items.append(token)
    return items


def _normalize_shadow_rel_path(raw: bytes) -> str:
    """Return one normalized repo-relative path token from one git byte payload."""
    return raw.decode('utf-8', errors='replace').strip().replace('\\', '/')


def _append_shadow_path(
    items: List[str],
    seen: Set[str],
    raw_path: str,
) -> None:
    """Append one normalized repo-relative path once."""
    token = str(raw_path or '').strip().replace('\\', '/')
    if not token or token in seen:
        return
    seen.add(token)
    items.append(token)


def _parse_shadow_worktree_delta_status(payload: bytes) -> Tuple[List[str], List[str], List[str]]:
    """Parse one `git status --porcelain=v1 -z` payload into sync-back path buckets."""
    modified: List[str] = []
    deleted: List[str] = []
    untracked: List[str] = []
    modified_seen: Set[str] = set()
    deleted_seen: Set[str] = set()
    untracked_seen: Set[str] = set()
    entries = payload.split(b'\0')
    index = 0
    while index < len(entries):
        raw_entry = entries[index]
        index += 1
        if not raw_entry:
            continue
        status_entry = raw_entry.decode('utf-8', errors='replace')
        if len(status_entry) < 3:
            continue
        status = status_entry[:2]
        path = _normalize_shadow_rel_path(raw_entry[3:])
        if not path:
            continue
        if status == _STATUS_IGNORED_TOKEN:
            continue
        if status == _STATUS_UNTRACKED_TOKEN:
            _append_shadow_path(untracked, untracked_seen, path)
            continue
        if any(marker in status for marker in _STATUS_RENAME_MARKERS):
            if index >= len(entries):
                raise RuntimeError('Malformed git status rename entry in shadow worktree delta.')
            target = _normalize_shadow_rel_path(entries[index])
            index += 1
            if 'R' in status:
                _append_shadow_path(deleted, deleted_seen, path)
            _append_shadow_path(modified, modified_seen, target)
            continue
        if 'D' in status:
            _append_shadow_path(deleted, deleted_seen, path)
            continue
        _append_shadow_path(modified, modified_seen, path)
    return modified, deleted, untracked


def _parse_env_entries(entries: Sequence[str]) -> Dict[str, str]:
    """Parse repeated KEY=VALUE assignments."""
    env: Dict[str, str] = {}
    for raw in entries:
        token = str(raw or '').strip()
        if not token:
            continue
        if '=' not in token:
            message = 'Invalid --env value "{0}"; expected KEY=VALUE.'.format(token)
            raise ValueError(message)
        key, value = token.split('=', 1)
        key = key.strip()
        if not key:
            message = 'Invalid --env value "{0}"; empty KEY.'.format(token)
            raise ValueError(message)
        env[key] = value
    return env


def _snapshot_paths(root: Path, env: Dict[str, str]) -> List[str]:
    """Return one stable repo snapshot path list."""
    seen: Set[str] = set()
    paths: List[str] = []

    def _append(items: Iterable[str]) -> None:
        for raw in items:
            token = str(raw or '').strip().replace('\\', '/')
            if not token or token in seen:
                continue
            seen.add(token)
            paths.append(token)

    _append(
        _run_git_null_lines(root, ['ls-files', '--cached', '--others', '--exclude-standard', '-z'])
    )
    _append(_git_metadata_paths(root))
    _append(_extra_snapshot_paths(root, env))
    return paths


def _git_metadata_paths(root: Path) -> List[str]:
    """Return `.git` metadata paths required for shadow git operations."""
    git_root = root / '.git'
    if git_root.is_file():
        return ['.git']
    if not git_root.exists():
        return []
    items: List[str] = []
    for path in sorted(git_root.rglob('*')):
        if path.is_dir():
            continue
        rel = path.relative_to(root).as_posix()
        name = path.name
        if rel.startswith(_GIT_HOOKS_PREFIX):
            continue
        if name.endswith(_GIT_LOCK_SUFFIX):
            continue
        items.append(rel)
    return items


def _extra_snapshot_paths(root: Path, env: Dict[str, str]) -> List[str]:
    """Return extra repo-relative paths referenced by known shadow-sensitive env vars."""
    items: List[str] = []
    for key in _SYNC_ENV_PATHS:
        raw = str(env.get(key, '') or '').strip()
        if not raw:
            continue
        candidate = Path(raw)
        if candidate.is_absolute():
            try:
                rel = candidate.resolve().relative_to(root.resolve()).as_posix()
            except (OSError, ValueError):
                continue
        else:
            rel = candidate.as_posix()
        target = (root / rel).resolve()
        if not target.exists():
            continue
        items.append(rel)
    return items


def _reset_shadow_root_local(path: Path) -> None:
    """Remove and recreate one local shadow root."""
    _remove_shadow_root_local(path)
    path.mkdir(parents=True, exist_ok=True)


def _remove_shadow_root_local(path: Path) -> None:
    """Remove one local shadow root when it exists."""
    with contextlib.suppress(FileNotFoundError):
        shutil.rmtree(str(path))


def _reset_shadow_root_host(root: Path, service: str, shadow_root: str) -> None:
    """Remove and recreate one host-driven shadow root inside the gate container."""
    command = [
        *_compose_base_command(root),
        'exec',
        '-T',
        service,
        'sh',
        '-lc',
        'rm -rf {0} && mkdir -p {0}'.format(shlex.quote(str(shadow_root))),
    ]
    result = _run_process(command, cwd=root)
    if result.returncode != 0:
        message = 'Failed to reset docker shadow root: {0}'.format(shadow_root)
        raise RuntimeError(message)


def _remove_shadow_root_host(root: Path, service: str, shadow_root: str) -> None:
    """Remove one host-driven shadow root inside the gate container."""
    command = [
        *_compose_base_command(root),
        'exec',
        '-T',
        service,
        'sh',
        '-lc',
        'rm -rf {0}'.format(shlex.quote(str(shadow_root))),
    ]
    result = _run_process(command, cwd=root)
    if result.returncode != 0:
        message = 'Failed to remove docker shadow root: {0}'.format(shadow_root)
        raise RuntimeError(message)


def _stream_snapshot_tar(
    source_root: Path,
    rel_paths: Sequence[str],
    sink,
) -> None:
    """Write the selected repo snapshot into one tar stream."""
    with tarfile.open(fileobj=sink, mode='w|') as archive:
        for rel in rel_paths:
            path = source_root / rel
            if not os.path.lexists(str(path)):
                continue
            archive.add(str(path), arcname=rel, recursive=False)


def _materialize_shadow_local(source_root: Path, shadow_root: Path, env: Dict[str, str]) -> None:
    """Materialize the selected repo snapshot into one local shadow root."""
    _reset_shadow_root_local(shadow_root)
    rel_paths = _snapshot_paths(source_root, env)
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
        message = 'Failed to materialize local shadow root: {0}'.format(
            stderr.decode('utf-8', errors='replace').strip()
        )
        raise RuntimeError(message)


def _materialize_shadow_host(
    root: Path, service: str, shadow_root: str, env: Dict[str, str]
) -> None:
    """Materialize the selected repo snapshot into the running gate container."""
    _reset_shadow_root_host(root, service, shadow_root)
    rel_paths = _snapshot_paths(root, env)
    command = [
        *_compose_base_command(root),
        'exec',
        '-T',
        service,
        'tar',
        '-xf',
        '-',
        '-C',
        str(shadow_root),
    ]
    process = subprocess.Popen(  # noqa: S603
        command,
        cwd=str(root),
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    if process.stdin is None:
        raise RuntimeError('Expected stdin pipe for docker shadow tar extraction.')
    try:
        _stream_snapshot_tar(root, rel_paths, process.stdin)
    finally:
        process.stdin.close()
    stderr = bytes(process.stderr.read() if process.stderr is not None else b'')
    code = process.wait()
    if code != 0:
        message = 'Failed to materialize docker shadow root: {0}'.format(
            stderr.decode('utf-8', errors='replace').strip()
        )
        raise RuntimeError(message)


def _shadow_command_env(base_env: Dict[str, str], shadow_root: str) -> Dict[str, str]:
    """Build the environment used for one shadow command."""
    env = sanitize_shadow_env(base_env)
    env[DOCKER_SHADOW_ACTIVE_ENV] = '1'
    env['AUTONOMY_REPO_ROOT'] = str(shadow_root)
    env['PYTHONPYCACHEPREFIX'] = _shadow_pycache_prefix(shadow_root)
    return env


def _shadow_pycache_prefix(shadow_root: str) -> str:
    """Return one per-invocation pycache path rooted under the shadow repo."""
    suffix = '{0}-{1}'.format(os.getpid(), time.time_ns())
    return '{0}/var/cache/pycache/{1}'.format(str(shadow_root).rstrip('/'), suffix)


def _docker_env_args(env: Dict[str, str]) -> List[str]:
    """Build docker `-e` args for one environment map."""
    args: List[str] = []
    for key in sorted(env):
        value = str(env[key])
        if not value:
            continue
        args.extend(['-e', '{0}={1}'.format(key, value)])
    return args


def _run_shadow_command_host(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    command: Sequence[str],
    env: Dict[str, str],
) -> int:
    """Run one shadowed repo command through the gate container."""
    command_env = _shadow_command_env(env, shadow_root)
    result = _run_process(
        [
            *_compose_base_command(root),
            'exec',
            '-T',
            *_docker_env_args(command_env),
            service,
            ENTRYPOINT_SCRIPT,
            *list(command),
        ],
        cwd=root,
    )
    return int(result.returncode)


def _run_shadow_command_local(
    *,
    shadow_root: Path,
    command: Sequence[str],
    env: Dict[str, str],
) -> int:
    """Run one shadowed repo command from inside the gate container."""
    command_env = dict(os.environ)
    command_env.update(_shadow_command_env(env, str(shadow_root)))
    result = _run_process(
        [ENTRYPOINT_SCRIPT, *list(command)],
        cwd=shadow_root,
        env=command_env,
    )
    return int(result.returncode)


def _collect_shadow_worktree_delta_local(
    shadow_root: Path,
) -> Tuple[List[str], List[str], List[str]]:
    """Return modified, deleted, and untracked shadow paths."""
    payload = _run_git_capture_bytes(
        shadow_root,
        ['status', '--porcelain=v1', '-z', '--untracked-files=all'],
    )
    return _parse_shadow_worktree_delta_status(payload)


def _run_shadow_git_capture_bytes(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    args: Sequence[str],
) -> bytes:
    """Run one git command inside the docker shadow repo and return binary stdout."""
    command_env = _shadow_command_env({}, shadow_root)
    code, stdout, stderr = _run_capture(
        [
            *_compose_base_command(root),
            'exec',
            '-T',
            *_docker_env_args(command_env),
            service,
            ENTRYPOINT_SCRIPT,
            'git',
            *list(args),
        ],
        cwd=root,
    )
    if code != 0:
        message = 'Failed to inspect docker shadow delta: {0}'.format(
            stderr.decode('utf-8', errors='replace').strip()
        )
        raise RuntimeError(message)
    return stdout


def _collect_shadow_worktree_delta_host(
    root: Path,
    *,
    service: str,
    shadow_root: str,
) -> Tuple[List[str], List[str], List[str]]:
    """Return modified, deleted, and untracked paths from the shadow repo in docker."""
    payload = _run_shadow_git_capture_bytes(
        root,
        service=service,
        shadow_root=shadow_root,
        args=['status', '--porcelain=v1', '-z', '--untracked-files=all'],
    )
    return _parse_shadow_worktree_delta_status(payload)


def _copy_shadow_paths_back_host(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    paths: Sequence[str],
) -> None:
    """Copy selected shadow paths back onto the host worktree."""
    normalized = [
        str(path or '').strip().replace('\\', '/') for path in paths if str(path or '').strip()
    ]
    if not normalized:
        return
    command = [
        *_compose_base_command(root),
        'exec',
        '-T',
        service,
        'tar',
        '-cf',
        '-',
        '-C',
        str(shadow_root),
        '--',
        *normalized,
    ]
    process = subprocess.Popen(  # noqa: S603
        command,
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if process.stdout is None:
        raise RuntimeError('Expected stdout pipe for docker shadow copy-back.')
    try:
        _extract_tar_stream(process.stdout, root)
    finally:
        process.stdout.close()
    stderr = bytes(process.stderr.read() if process.stderr is not None else b'')
    code = process.wait()
    if code != 0:
        message = 'Failed to copy shadow files back to host: {0}'.format(
            stderr.decode('utf-8', errors='replace').strip()
        )
        raise RuntimeError(message)


def _extract_tar_stream(stream, target_root: Path) -> None:
    """Extract one tar stream into the target root with path validation."""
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
    """Delete one repo-relative path set from the host worktree."""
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


def _sync_back_worktree_host(
    root: Path,
    *,
    service: str,
    shadow_root: str,
) -> None:
    """Copy shadow worktree edits back to the host repo."""
    modified, deleted, untracked = _collect_shadow_worktree_delta_host(
        root,
        service=service,
        shadow_root=shadow_root,
    )
    deleted_set = set(deleted)
    copy_paths = [path for path in [*modified, *untracked] if path not in deleted_set]
    _copy_shadow_paths_back_host(
        root,
        service=service,
        shadow_root=shadow_root,
        paths=copy_paths,
    )
    _delete_host_paths(root, deleted)


def _run_host(parsed) -> int:
    """Execute one host-driven shadow run inside the docker gate."""
    root = repo_root()
    env = _parse_env_entries(parsed.env_entries)
    shadow_root, ephemeral = _resolve_shadow_root(str(parsed.shadow_root))
    if parsed.cleanup_only:
        _remove_shadow_root_host(root, str(parsed.service), shadow_root)
        return 0
    try:
        if parsed.prepare_only:
            _materialize_shadow_host(root, parsed.service, shadow_root, env)
            return 0
        if not parsed.reuse_shadow_root:
            _materialize_shadow_host(root, parsed.service, shadow_root, env)
        code = _run_shadow_command_host(
            root,
            service=str(parsed.service),
            shadow_root=shadow_root,
            command=parsed.command,
            env=env,
        )
        if parsed.sync_back == SYNC_BACK_WORKTREE:
            _sync_back_worktree_host(
                root,
                service=str(parsed.service),
                shadow_root=shadow_root,
            )
        return int(code)
    finally:
        if ephemeral and not parsed.prepare_only and not parsed.reuse_shadow_root:
            with contextlib.suppress(RuntimeError):
                _remove_shadow_root_host(root, str(parsed.service), shadow_root)


def _run_container(parsed) -> int:
    """Execute one container-local shadow run from an existing docker gate shell."""
    source_root = repo_root()
    shadow_root_raw, ephemeral = _resolve_shadow_root(str(parsed.shadow_root))
    shadow_root = Path(shadow_root_raw)
    env = _parse_env_entries(parsed.env_entries)
    if parsed.cleanup_only:
        _remove_shadow_root_local(shadow_root)
        return 0
    try:
        if parsed.prepare_only:
            _materialize_shadow_local(source_root, shadow_root, env)
            return 0
        if not parsed.reuse_shadow_root:
            _materialize_shadow_local(source_root, shadow_root, env)
        return _run_shadow_command_local(
            shadow_root=shadow_root,
            command=parsed.command,
            env=env,
        )
    finally:
        if ephemeral and not parsed.prepare_only and not parsed.reuse_shadow_root:
            _remove_shadow_root_local(shadow_root)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    del argv
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
