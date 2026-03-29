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

RunGitNullLines = Callable[[Path, Sequence[str]], List[str]]
RunGitCaptureBytes = Callable[[Path, Sequence[str]], bytes]
RunCapture = Callable[..., Tuple[int, bytes, bytes]]
RunProcess = Callable[..., object]
ComposeBaseCommand = Callable[[Path], List[str]]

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
    args: Sequence[str],
    error_context: str,
    compose_base_command_fn: ComposeBaseCommand,
    run_capture_fn: RunCapture,
    entrypoint_script: str,
) -> bytes:
    """Run one git command against the container-mounted source repo and return stdout."""
    code, stdout, stderr = run_capture_fn(
        [
            *compose_base_command_fn(root),
            'exec',
            '-T',
            service,
            entrypoint_script,
            'git',
            *list(args),
        ],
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
    compose_base_command_fn: ComposeBaseCommand,
    run_capture_fn: RunCapture,
    entrypoint_script: str,
) -> Optional[str]:
    """Resolve the source git object directory inside the running gate container."""
    try:
        return _decode_git_path_payload(
            _run_repo_git_capture_bytes_host(
                root,
                service=service,
                args=_GIT_OBJECTS_PATH_ARGS,
                error_context='resolve docker git objects',
                compose_base_command_fn=compose_base_command_fn,
                run_capture_fn=run_capture_fn,
                entrypoint_script=entrypoint_script,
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
) -> None:
    """Write one alternates file inside the docker shadow repo."""
    result = run_process_fn(
        [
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
            (
                'mkdir -p "$DI_EFFECT_SHADOW_ROOT/.git/objects/info" '
                '&& printf "%s\\n" "$DI_EFFECT_SOURCE_GIT_OBJECTS" '
                '> "$DI_EFFECT_SHADOW_ROOT/.git/objects/info/alternates"'
            ),
        ],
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
