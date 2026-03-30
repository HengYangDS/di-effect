"""Shadow workspace materialization helpers.

Responsibility: define reusable snapshot, git-object reuse, and delta parsing helpers for Docker
shadow execution.
Usage: imported by `scripts.run.run_docker_shadow_exec` to materialize local or host-driven shadow
workspaces.
Boundary: callers provide process runners and compose-command builders for external execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from scripts.run import docker_shadow_state
from scripts.run import docker_shadow_transfer

# ============================================================================
# Config
# ============================================================================

CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
MCP_EVENT_LOG_PATH_ENV = 'DI_EFFECT_MCP_EVENT_LOG_PATH'
_GIT_HOOKS_PREFIX = '.git/hooks/'
_GIT_LOCK_SUFFIX = '.lock'
_GIT_OBJECTS_PREFIX = '.git/objects/'
_GIT_OBJECTS_ALTERNATES_RELATIVE = '.git/objects/info/alternates'
_SYNC_ENV_PATHS = (
    CHANGED_FILES_MANIFEST_ENV,
    MCP_EVENT_LOG_PATH_ENV,
)
_STATUS_UNTRACKED_TOKEN = '??'
_STATUS_IGNORED_TOKEN = '!!'
_STATUS_RENAME_MARKERS = frozenset({'R', 'C'})
_GIT_OBJECTS_PATH_ARGS = ('rev-parse', '--path-format=absolute', '--git-path', 'objects')
_GIT_HEAD_PATH_ARGS = ('rev-parse', 'HEAD')
_REFRESH_GIT_TOP_LEVEL_FILES = (
    'AUTO_MERGE',
    'CHERRY_PICK_HEAD',
    'config',
    'HEAD',
    'index',
    'MERGE_HEAD',
    'MERGE_MSG',
    'ORIG_HEAD',
    'packed-refs',
    'REBASE_HEAD',
    'REVERT_HEAD',
    'shallow',
)
_REFRESH_GIT_TREE_PREFIXES = (
    'info',
    'refs',
    'rebase-apply',
    'rebase-merge',
    'sequencer',
)

RunGitNullLines = Callable[[Path, Sequence[str]], List[str]]
RunGitCaptureBytes = Callable[[Path, Sequence[str]], bytes]
RunCapture = Callable[..., Tuple[int, bytes, bytes]]
RunProcess = Callable[..., object]
ComposeBaseCommand = Callable[[Path], List[str]]
ExecCommandBuilder = Callable[..., List[str]]

_copy_snapshot_paths_host = docker_shadow_transfer._copy_snapshot_paths_host
_copy_snapshot_paths_local = docker_shadow_transfer._copy_snapshot_paths_local
_delete_shadow_state = docker_shadow_state._delete_shadow_state
_load_docker_container_cache = docker_shadow_state._load_docker_container_cache
_load_shadow_state = docker_shadow_state._load_shadow_state
_state_cached_docker_objects_dir = docker_shadow_state._state_cached_docker_objects_dir
_state_matches_docker_alternates = docker_shadow_state._state_matches_docker_alternates
_write_docker_container_cache = docker_shadow_state._write_docker_container_cache
_write_shadow_state = docker_shadow_state._write_shadow_state

# ============================================================================
# Helpers
# ============================================================================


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


def _source_head_commit(
    root: Path,
    *,
    run_git_capture_bytes_fn: RunGitCaptureBytes,
) -> str:
    """Resolve the current source-repo HEAD commit for one shadow refresh decision."""
    try:
        return _decode_git_path_payload(run_git_capture_bytes_fn(root, _GIT_HEAD_PATH_ARGS)) or ''
    except RuntimeError:
        return ''


def _source_worktree_delta(
    root: Path,
    *,
    run_git_capture_bytes_fn: RunGitCaptureBytes,
) -> Tuple[List[str], List[str], List[str]]:
    """Return modified, deleted, and untracked source-repo paths."""
    payload = run_git_capture_bytes_fn(
        root,
        ['status', '--porcelain=v1', '-z', '--untracked-files=all'],
    )
    return _parse_shadow_worktree_delta_status(payload)


def _snapshot_paths(
    root: Path,
    env: Dict[str, str],
    *,
    run_git_null_lines_fn: RunGitNullLines,
    include_git_objects: bool = True,
) -> List[str]:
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
        run_git_null_lines_fn(
            root, ['ls-files', '--cached', '--others', '--exclude-standard', '-z']
        )
    )
    _append(_git_metadata_paths(root, include_objects=include_git_objects))
    _append(_extra_snapshot_paths(root, env))
    return paths


def _git_metadata_paths(root: Path, *, include_objects: bool = True) -> List[str]:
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
        if not include_objects and rel.startswith(_GIT_OBJECTS_PREFIX):
            continue
        if rel.startswith(_GIT_HOOKS_PREFIX):
            continue
        if name.endswith(_GIT_LOCK_SUFFIX):
            continue
        items.append(rel)
    return items


def _refresh_git_metadata_paths(root: Path, *, include_objects: bool = False) -> List[str]:
    """Return the minimal `.git` metadata contract required for one refresh sync."""
    git_root = root / '.git'
    if git_root.is_file():
        return ['.git']
    if not git_root.exists():
        return []
    items: List[str] = []
    seen: Set[str] = set()

    def _append_path(path: Path) -> None:
        if not path.exists() or path.is_dir():
            return
        rel = path.relative_to(root).as_posix()
        name = path.name
        if rel.startswith(_GIT_HOOKS_PREFIX):
            return
        if not include_objects and rel.startswith(_GIT_OBJECTS_PREFIX):
            return
        if name.endswith(_GIT_LOCK_SUFFIX):
            return
        if rel in seen:
            return
        seen.add(rel)
        items.append(rel)

    for name in _REFRESH_GIT_TOP_LEVEL_FILES:
        _append_path(git_root / name)
    for prefix in _REFRESH_GIT_TREE_PREFIXES:
        tree_root = git_root / prefix
        if tree_root.is_file():
            _append_path(tree_root)
            continue
        if not tree_root.exists():
            continue
        for path in sorted(tree_root.rglob('*')):
            _append_path(path)
    if include_objects:
        objects_root = git_root / 'objects'
        if objects_root.exists():
            for path in sorted(objects_root.rglob('*')):
                _append_path(path)
    return items


def _resolve_git_objects_dir_local(
    root: Path,
    *,
    run_git_capture_bytes_fn: RunGitCaptureBytes,
) -> Optional[str]:
    """Resolve the source git object directory for one local shadow materialization."""
    if not (root / '.git').is_dir():
        return None
    try:
        return _decode_git_path_payload(run_git_capture_bytes_fn(root, _GIT_OBJECTS_PATH_ARGS))
    except RuntimeError:
        return None


def _write_git_alternates_file_local(shadow_root: Path, source_objects_dir: str) -> None:
    """Write one local shadow alternates file that reuses the source object store."""
    alternates_path = shadow_root / Path(_GIT_OBJECTS_ALTERNATES_RELATIVE)
    alternates_path.parent.mkdir(parents=True, exist_ok=True)
    alternates_path.write_text('{0}\n'.format(str(source_objects_dir).strip()), encoding='utf-8')


def _run_repo_git_capture_bytes_host(
    root: Path,
    *,
    service: str,
    repo_root_in_container: str,
    args: Sequence[str],
    error_context: str,
    compose_base_command_fn: ComposeBaseCommand,
    run_capture_fn: RunCapture,
    exec_command_builder: Optional[ExecCommandBuilder] = None,
) -> bytes:
    """Run one git command against the container-mounted source repo and return stdout."""
    command = (
        exec_command_builder(
            command=['git', *list(args)],
            env=None,
            workdir=repo_root_in_container,
        )
        if exec_command_builder is not None
        else [
            *compose_base_command_fn(root),
            'exec',
            '-T',
            '-w',
            repo_root_in_container,
            service,
            'git',
            *list(args),
        ]
    )
    code, stdout, stderr = run_capture_fn(
        command,
        cwd=root,
    )
    if code != 0:
        message = 'Failed to {0}: {1}'.format(
            error_context,
            stderr.decode('utf-8', errors='replace').strip(),
        )
        raise RuntimeError(message)
    return stdout


def _resolve_git_objects_dir_host(
    root: Path,
    *,
    service: str,
    repo_root_in_container: str,
    compose_base_command_fn: ComposeBaseCommand,
    run_capture_fn: RunCapture,
    exec_command_builder: Optional[ExecCommandBuilder] = None,
) -> Optional[str]:
    """Resolve the source git object directory inside the running gate container."""
    try:
        return _decode_git_path_payload(
            _run_repo_git_capture_bytes_host(
                root,
                service=service,
                repo_root_in_container=repo_root_in_container,
                args=_GIT_OBJECTS_PATH_ARGS,
                error_context='resolve docker git objects',
                compose_base_command_fn=compose_base_command_fn,
                run_capture_fn=run_capture_fn,
                exec_command_builder=exec_command_builder,
            )
        )
    except RuntimeError:
        return None


def _write_git_alternates_file_host(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    source_objects_dir: str,
    compose_base_command_fn: ComposeBaseCommand,
    run_process_fn: RunProcess,
    exec_command_builder: Optional[ExecCommandBuilder] = None,
) -> None:
    """Write one alternates file inside the docker shadow repo."""
    shell_command = (
        'mkdir -p "$DI_EFFECT_SHADOW_ROOT/.git/objects/info" '
        '&& printf "%s\\n" "$DI_EFFECT_SOURCE_GIT_OBJECTS" '
        '> "$DI_EFFECT_SHADOW_ROOT/.git/objects/info/alternates"'
    )
    result = run_process_fn(
        (
            exec_command_builder(
                command=['sh', '-lc', shell_command],
                env={
                    'DI_EFFECT_SHADOW_ROOT': str(shadow_root),
                    'DI_EFFECT_SOURCE_GIT_OBJECTS': str(source_objects_dir).strip(),
                },
            )
            if exec_command_builder is not None
            else [
                *compose_base_command_fn(root),
                'exec',
                '-T',
                '-e',
                'DI_EFFECT_SHADOW_ROOT={0}'.format(str(shadow_root)),
                '-e',
                'DI_EFFECT_SOURCE_GIT_OBJECTS={0}'.format(str(source_objects_dir).strip()),
                service,
                'sh',
                '-lc',
                shell_command,
            ]
        ),
        cwd=root,
    )
    if int(getattr(result, 'returncode', 0)) != 0:
        message = 'Failed to write docker shadow alternates file: {0}'.format(shadow_root)
        raise RuntimeError(message)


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


def _decode_git_path_payload(payload: bytes) -> Optional[str]:
    """Decode one git path payload into one normalized absolute path token."""
    token = payload.decode('utf-8', errors='replace').strip().replace('\\', '/')
    return token or None


def _extra_snapshot_paths(root: Path, env: Dict[str, str]) -> List[str]:
    """Return extra repo-relative paths referenced by known shadow-sensitive env vars."""
    items: List[str] = []
    resolved_root = root.resolve()
    for key in _SYNC_ENV_PATHS:
        raw = str(env.get(key, '') or '').strip()
        if not raw:
            continue
        candidate = Path(raw)
        if candidate.is_absolute():
            try:
                rel = candidate.resolve().relative_to(resolved_root).as_posix()
            except (OSError, ValueError):
                continue
        else:
            rel = candidate.as_posix()
        target = (root / rel).resolve()
        if not target.exists():
            continue
        items.append(rel)
    return items


def _materialize_shadow_local(
    source_root: Path,
    shadow_root: Path,
    env: Dict[str, str],
    *,
    reset_shadow_root_fn: Callable[[Path], None],
    run_git_capture_bytes_fn: RunGitCaptureBytes,
    run_git_null_lines_fn: RunGitNullLines,
) -> None:
    """Materialize the selected repo snapshot into one local shadow root.

    Args:
        source_root (Path): Source repo root.
        shadow_root (Path): Target local shadow root.
        env (Dict[str, str]): Environment values that can add extra snapshot paths.
        reset_shadow_root_fn (Callable[[Path], None]): Shadow-root reset helper.
        run_git_capture_bytes_fn (RunGitCaptureBytes): Git capture helper.
        run_git_null_lines_fn (RunGitNullLines): NUL-delimited git path helper.
    """
    reset_shadow_root_fn(shadow_root)
    source_objects_dir = _resolve_git_objects_dir_local(
        source_root,
        run_git_capture_bytes_fn=run_git_capture_bytes_fn,
    )
    rel_paths = _snapshot_paths(
        source_root,
        env,
        run_git_null_lines_fn=run_git_null_lines_fn,
        include_git_objects=not bool(source_objects_dir),
    )
    _copy_snapshot_paths_local(source_root, shadow_root, rel_paths)
    if source_objects_dir:
        _write_git_alternates_file_local(
            shadow_root,
            source_objects_dir,
        )


def _materialize_shadow_host(
    root: Path,
    service: str,
    shadow_root: str,
    env: Dict[str, str],
    *,
    reset_shadow_root_fn: Callable[[], None],
    run_git_null_lines_fn: RunGitNullLines,
    compose_base_command_fn: ComposeBaseCommand,
    run_capture_fn: RunCapture,
    run_process_fn: RunProcess,
    repo_root_in_container: str,
    exec_command_builder: ExecCommandBuilder,
    container_id: str = '',
) -> str:
    """Materialize the selected repo snapshot into the running gate container.

    Args:
        root (Path): Source repo root on the host.
        service (str): Compose service name.
        shadow_root (str): Container-local shadow root path.
        env (Dict[str, str]): Environment values that can add extra snapshot paths.
        reset_shadow_root_fn (Callable[[], None]): Shadow-root reset helper.
        run_git_null_lines_fn (RunGitNullLines): NUL-delimited git path helper.
        compose_base_command_fn (ComposeBaseCommand): Compose base-command builder.
        run_capture_fn (RunCapture): Capture runner for subprocess commands.
        run_process_fn (RunProcess): Process runner for non-captured commands.
        repo_root_in_container (str): Mounted repo root inside the running gate container.
        exec_command_builder (ExecCommandBuilder): Host-side exec-command builder.
        container_id (str): Running gate-container id for cached object-store reuse.

    Returns:
        str: Resolved source git-objects directory, or an empty string.
    """
    reset_shadow_root_fn()
    source_objects_dir = (
        _load_docker_container_cache(root, container_id=container_id).get('source_objects_dir', '')
        if container_id
        else ''
    )
    if not source_objects_dir:
        source_objects_dir = _resolve_git_objects_dir_host(
            root,
            service=service,
            repo_root_in_container=repo_root_in_container,
            compose_base_command_fn=compose_base_command_fn,
            run_capture_fn=run_capture_fn,
            exec_command_builder=exec_command_builder,
        )
        if container_id and source_objects_dir:
            _write_docker_container_cache(
                root,
                container_id=container_id,
                source_objects_dir=str(source_objects_dir),
            )
    rel_paths = _snapshot_paths(
        root,
        env,
        run_git_null_lines_fn=run_git_null_lines_fn,
        include_git_objects=not bool(source_objects_dir),
    )
    _copy_snapshot_paths_host(
        root,
        extract_command=exec_command_builder(
            command=['tar', '-xf', '-', '-C', str(shadow_root)],
            env=None,
            stdin_open=True,
        ),
        cwd=root,
        rel_paths=rel_paths,
    )
    if source_objects_dir:
        _write_git_alternates_file_host(
            root,
            service=service,
            shadow_root=shadow_root,
            source_objects_dir=source_objects_dir,
            compose_base_command_fn=compose_base_command_fn,
            run_process_fn=run_process_fn,
            exec_command_builder=exec_command_builder,
        )
    return str(source_objects_dir or '')


def _unique_rel_paths(*groups: Sequence[str]) -> List[str]:
    """Return a stable unique path list from one or more repo-relative path groups.

    Args:
        *groups (Sequence[str]): Repo-relative path groups.

    Returns:
        List[str]: Stable unique repo-relative paths.
    """
    items: List[str] = []
    seen = set()
    for group in groups:
        for raw in group:
            token = str(raw or '').strip().replace('\\', '/')
            if not token or token in seen:
                continue
            seen.add(token)
            items.append(token)
    return items


def _store_shadow_state_from_source(
    source_root: Path,
    *,
    shadow_root: str,
    run_git_capture_bytes_fn: RunGitCaptureBytes,
    docker_container_id: str = '',
    docker_source_objects_dir: str = '',
    docker_alternates_target: str = '',
) -> None:
    """Persist current source-side shadow metadata for one reusable root.

    Args:
        source_root (Path): Source repo root.
        shadow_root (str): Shadow-root identifier.
        run_git_capture_bytes_fn (RunGitCaptureBytes): Git capture helper.
        docker_container_id (str): Running gate-container id for cached host metadata.
        docker_source_objects_dir (str): Source git-objects path resolved in docker.
        docker_alternates_target (str): Alternates target currently configured in shadow git.
    """
    head = _source_head_commit(
        source_root,
        run_git_capture_bytes_fn=run_git_capture_bytes_fn,
    )
    modified, deleted, untracked = _source_worktree_delta(
        source_root,
        run_git_capture_bytes_fn=run_git_capture_bytes_fn,
    )
    _write_shadow_state(
        source_root,
        shadow_root=shadow_root,
        head=head,
        dirty_paths=_unique_rel_paths(modified, deleted, untracked),
        docker_container_id=docker_container_id,
        docker_source_objects_dir=docker_source_objects_dir,
        docker_alternates_target=docker_alternates_target,
    )


def _should_refresh_shadow_root(
    source_root: Path,
    *,
    shadow_root: str,
    run_git_capture_bytes_fn: RunGitCaptureBytes,
) -> Tuple[bool, str, List[str], List[str], List[str]]:
    """Return whether one existing shadow root can be refreshed safely.

    Args:
        source_root (Path): Source repo root.
        shadow_root (str): Shadow-root identifier.
        run_git_capture_bytes_fn (RunGitCaptureBytes): Git capture helper.

    Returns:
        Tuple[bool, str, List[str], List[str], List[str]]: Refresh readiness, head, modified,
            deleted, and untracked paths.
    """
    state = _load_shadow_state(
        source_root,
        shadow_root=shadow_root,
    )
    head = _source_head_commit(
        source_root,
        run_git_capture_bytes_fn=run_git_capture_bytes_fn,
    )
    modified, deleted, untracked = _source_worktree_delta(
        source_root,
        run_git_capture_bytes_fn=run_git_capture_bytes_fn,
    )
    current_dirty = set(_unique_rel_paths(modified, deleted, untracked))
    previous_dirty = {
        str(item or '').strip().replace('\\', '/')
        for item in state.get('dirty_paths', [])
        if str(item or '').strip()
    }
    can_refresh = bool(head) and str(state.get('head') or '').strip() == head
    can_refresh = can_refresh and not deleted and previous_dirty.issubset(current_dirty)
    return can_refresh, head, modified, deleted, untracked


def _refresh_shadow_local(
    source_root: Path,
    shadow_root: Path,
    env: Dict[str, str],
    *,
    run_git_capture_bytes_fn: RunGitCaptureBytes,
) -> bool:
    """Refresh one existing local shadow root when the source state allows it.

    Args:
        source_root (Path): Source repo root.
        shadow_root (Path): Existing local shadow root.
        env (Dict[str, str]): Environment values that can add extra snapshot paths.
        run_git_capture_bytes_fn (RunGitCaptureBytes): Git capture helper.

    Returns:
        bool: True when the shadow root was refreshed in place.
    """
    can_refresh, _head, modified, _deleted, untracked = _should_refresh_shadow_root(
        source_root,
        shadow_root=str(shadow_root),
        run_git_capture_bytes_fn=run_git_capture_bytes_fn,
    )
    if not can_refresh:
        return False
    source_objects_dir = _resolve_git_objects_dir_local(
        source_root,
        run_git_capture_bytes_fn=run_git_capture_bytes_fn,
    )
    rel_paths = _unique_rel_paths(
        modified,
        untracked,
        _refresh_git_metadata_paths(
            source_root,
            include_objects=not bool(source_objects_dir),
        ),
        _extra_snapshot_paths(source_root, env),
    )
    _copy_snapshot_paths_local(source_root, shadow_root, rel_paths)
    if source_objects_dir:
        _write_git_alternates_file_local(
            shadow_root,
            source_objects_dir,
        )
    return True


def _refresh_shadow_host(
    root: Path,
    service: str,
    shadow_root: str,
    env: Dict[str, str],
    *,
    compose_base_command_fn: ComposeBaseCommand,
    run_git_capture_bytes_fn: RunGitCaptureBytes,
    run_capture_fn: RunCapture,
    run_process_fn: RunProcess,
    repo_root_in_container: str,
    exec_command_builder: ExecCommandBuilder,
    container_id: str = '',
) -> Optional[str]:
    """Refresh one existing docker shadow root when the source state allows it.

    Args:
        root (Path): Source repo root on the host.
        service (str): Compose service name.
        shadow_root (str): Container-local shadow root path.
        env (Dict[str, str]): Environment values that can add extra snapshot paths.
        compose_base_command_fn (ComposeBaseCommand): Compose base-command builder.
        run_git_capture_bytes_fn (RunGitCaptureBytes): Git capture helper.
        run_capture_fn (RunCapture): Capture runner for subprocess commands.
        run_process_fn (RunProcess): Process runner for non-captured commands.
        repo_root_in_container (str): Mounted repo root inside the running gate container.
        exec_command_builder (ExecCommandBuilder): Host-side exec-command builder.
        container_id (str): Running gate-container id for cached object-store reuse.

    Returns:
        Optional[str]: Resolved source git-objects directory when refreshed, otherwise `None`.
    """
    can_refresh, _head, modified, _deleted, untracked = _should_refresh_shadow_root(
        root,
        shadow_root=shadow_root,
        run_git_capture_bytes_fn=run_git_capture_bytes_fn,
    )
    if not can_refresh:
        return None
    state = _load_shadow_state(root, shadow_root=shadow_root)
    source_objects_dir = _state_cached_docker_objects_dir(state, container_id=container_id)
    if not source_objects_dir:
        source_objects_dir = (
            _load_docker_container_cache(root, container_id=container_id).get(
                'source_objects_dir', ''
            )
            if container_id
            else ''
        )
    if not source_objects_dir:
        source_objects_dir = _resolve_git_objects_dir_host(
            root,
            service=service,
            repo_root_in_container=repo_root_in_container,
            compose_base_command_fn=compose_base_command_fn,
            run_capture_fn=run_capture_fn,
            exec_command_builder=exec_command_builder,
        )
        if container_id and source_objects_dir:
            _write_docker_container_cache(
                root,
                container_id=container_id,
                source_objects_dir=str(source_objects_dir),
            )
    rel_paths = _unique_rel_paths(
        modified,
        untracked,
        _refresh_git_metadata_paths(
            root,
            include_objects=not bool(source_objects_dir),
        ),
        _extra_snapshot_paths(root, env),
    )
    _copy_snapshot_paths_host(
        root,
        extract_command=exec_command_builder(
            command=['tar', '-xf', '-', '-C', str(shadow_root)],
            env=None,
            stdin_open=True,
        ),
        cwd=root,
        rel_paths=rel_paths,
    )
    if source_objects_dir and not _state_matches_docker_alternates(
        state,
        container_id=container_id,
        source_objects_dir=str(source_objects_dir or ''),
    ):
        _write_git_alternates_file_host(
            root,
            service=service,
            shadow_root=shadow_root,
            source_objects_dir=source_objects_dir,
            compose_base_command_fn=compose_base_command_fn,
            run_process_fn=run_process_fn,
            exec_command_builder=exec_command_builder,
        )
    return str(source_objects_dir or '')
