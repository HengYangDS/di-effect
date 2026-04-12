"""IDE shelf recovery helpers.

Responsibility: Recover hidden JetBrains shelf state into explicit task-worktree changes.
Usage: Import from recovery scripts that evacuate `.idea/shelf`.
Boundary: Reads metadata, archives shelves, applies patches, and optionally drops source state.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from contextlib import suppress
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.process.commands import decode_external_text
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree import ensure_task_worktree
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.repo.worktree_runtime import repair_primary_worktree_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'IdeShelfEntry',
    'IdeShelfRecoveryResult',
    'collect_ide_shelf_entries',
    'recover_ide_shelf',
]

# ============================================================================
# Types and Constants
# ============================================================================

_SHELF_DIR = Path('.idea') / 'shelf'
_PROJECT_DIR_TOKEN = '$PROJECT_DIR$/'  # noqa: S105
_IDE_SHELF_RECOVERY_ARTIFACTS_ROOT = HANDOFFS_ARTIFACTS_ROOT + '/ide_shelf'
_ARCHIVED_SOURCE_DIRNAME = 'source'
_RECOVERY_ID_PREFIX = 'r'
_RECOVERY_STAMP_FORMAT = '%y%m%d%H%M%S'
_RECOVERY_DIGEST_BYTES = 4
_PATCH_DIFF_MIN_PARTS = 4
_PORCELAIN_STATUS_PATH_OFFSET = 3
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# Public API
# ============================================================================


class IdeShelfEntry(NamedTuple):
    """Structured metadata for one shelf patch payload.

    Attributes:
        patch_path (Path): Absolute path to the shelf patch file.
        patch_relative_path (str): Patch path relative to the recovered shelf root.
        metadata_path (Optional[Path]): Absolute path to the JetBrains shelf metadata file.
        metadata_relative_path (Optional[str]): Metadata path relative to the recovered shelf root.
        description (str): Human-facing description for the shelf entry.
        changed_paths (Tuple[str, ...]): Repository-relative paths changed by the patch.
    """

    patch_path: Path
    patch_relative_path: str
    metadata_path: Optional[Path]
    metadata_relative_path: Optional[str]
    description: str
    changed_paths: Tuple[str, ...]


class IdeShelfRecoveryResult(NamedTuple):
    """Structured result for one IDE shelf recovery run.

    Attributes:
        source_status (PrimaryWorktreeStatus): Source checkout status before recovery.
        source_shelf_root (Path): Source `.idea/shelf` directory that was recovered.
        target_root (Path): Target checkout or task worktree that received the patch payloads.
        target_branch (str): Target branch name used for the recovery.
        archive_root (Path): Archive directory that stores the copied source shelf state.
        bootstrap (Optional[TaskWorktreeBootstrapResult]): Bootstrap result when a new task
            worktree was created.
        entries (Tuple[IdeShelfEntry, ...]): Shelf entries discovered in the source shelf root.
        applied_paths (Tuple[str, ...]): Deduplicated repository-relative paths applied to the
            target worktree.
        dropped_source (bool): Whether the source shelf root was removed after recovery.
        primary_repaired (bool): Whether the primary worktree branch was repaired after recovery.
    """

    source_status: PrimaryWorktreeStatus
    source_shelf_root: Path
    target_root: Path
    target_branch: str
    archive_root: Path
    bootstrap: Optional[TaskWorktreeBootstrapResult]
    entries: Tuple[IdeShelfEntry, ...]
    applied_paths: Tuple[str, ...]
    dropped_source: bool
    primary_repaired: bool


def collect_ide_shelf_entries(root: Path) -> Tuple[IdeShelfEntry, ...]:
    """Collect patch-bearing shelf entries from one checkout root.

    Args:
        root (Path): Checkout root that contains the `.idea/shelf` tree.

    Returns:
        Tuple[IdeShelfEntry, ...]: Parsed shelf entries that contain patch payloads.
    """
    return _collect_ide_shelf_entries_from_root(Path(root).resolve())


def recover_ide_shelf(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    branch_name: Optional[object] = None,
    target_path: Optional[Path] = None,
    base_ref: Optional[str] = None,
    expected_primary_branch: Optional[str] = None,
    drop_source: bool = False,
    repair_primary: bool = False,
) -> IdeShelfRecoveryResult:
    """Recover one hidden `.idea/shelf` tree into explicit task-worktree state.

    Args:
        root (Path): Repository root used to evaluate primary-worktree state.
        current_root (Optional[Path]): Current checkout root that contains the shelf tree.
        branch_name (Optional[object]): Optional task branch override for the recovery target.
        target_path (Optional[Path]): Optional explicit target worktree path override.
        base_ref (Optional[str]): Optional base ref used when bootstrapping a new target worktree.
        expected_primary_branch (Optional[str]): Optional expected primary branch override.
        drop_source (bool): Remove the source `.idea/shelf` tree after a successful recovery.
        repair_primary (bool): Repair the primary worktree branch after dropping the source shelf.

    Returns:
        IdeShelfRecoveryResult: Structured recovery result for the completed operation.

    Raises:
        RuntimeError: If the requested recovery mode is invalid, the source shelf tree is missing,
            the target worktree is dirty, or no patch payloads are found.
    """
    if repair_primary and not drop_source:
        raise RuntimeError(
            'repair_primary requires drop_source=True so the primary checkout is clean before repair.'
        )
    source_root = Path(current_root or root).resolve()
    status = evaluate_primary_worktree_branch(
        root,
        current_root=source_root,
        expected_branch=expected_primary_branch,
    )
    source_shelf_root = source_root / _SHELF_DIR
    if not _normalize_long_path(source_shelf_root).is_dir():
        message = 'No .idea/shelf directory found in the current checkout: {0}'.format(
            source_root.as_posix()
        )
        raise RuntimeError(message)
    entries = collect_ide_shelf_entries(source_root)
    target_branch, target_root, bootstrap = _resolve_recovery_target(
        root,
        status=status,
        branch_name=branch_name,
        target_path=target_path,
        base_ref=base_ref,
    )
    if _worktree_has_non_shelf_changes(target_root):
        message = 'Refusing to recover IDE shelf into a dirty worktree: {0}'.format(
            target_root.as_posix()
        )
        raise RuntimeError(message)
    recovery_id = _build_recovery_id(status, entries=entries)
    archive_root = (target_root / _IDE_SHELF_RECOVERY_ARTIFACTS_ROOT / recovery_id).resolve()
    archived_shelf_root = archive_root / _ARCHIVED_SOURCE_DIRNAME
    _mkdir_long_path(archived_shelf_root.parent, parents=True, exist_ok=True)
    _copytree_long_path(source_shelf_root, archived_shelf_root)
    if not entries:
        message = (
            'Recovered hidden shelf tree to {0}, but no patch payloads were found. '
            'Manual recovery is required.'
        ).format(archive_root.as_posix())
        raise RuntimeError(message)
    applied_paths: List[str] = []
    for entry in entries:
        archived_patch = archived_shelf_root / entry.patch_relative_path
        _git_apply_bytes(target_root, _read_bytes(archived_patch))
        applied_paths = _combine_paths(tuple(applied_paths), entry.changed_paths)
    dropped = False
    repaired = False
    if drop_source:
        shutil.rmtree(_normalize_long_path(source_shelf_root))
        dropped = True
        if status.primary_is_current and repair_primary:
            repaired_status = repair_primary_worktree_branch(
                status.primary_worktree.path,
                current_root=status.primary_worktree.path,
                expected_branch=status.expected_branch,
            )
            repaired = repaired_status.primary_matches_expected
    return IdeShelfRecoveryResult(
        source_status=status,
        source_shelf_root=source_shelf_root,
        target_root=target_root,
        target_branch=target_branch,
        archive_root=archive_root,
        bootstrap=bootstrap,
        entries=entries,
        applied_paths=tuple(applied_paths),
        dropped_source=dropped,
        primary_repaired=repaired,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_ide_shelf_entries_from_root(root: Path) -> Tuple[IdeShelfEntry, ...]:
    shelf_root = root / _SHELF_DIR
    if not _normalize_long_path(shelf_root).is_dir():
        return ()
    metadata_by_patch = _load_metadata_by_patch(root, shelf_root)
    entries: List[IdeShelfEntry] = []
    for patch_path in sorted(shelf_root.rglob('*.patch'), key=lambda path: path.as_posix()):
        patch_key = patch_path.resolve()
        metadata_path, description = metadata_by_patch.get(patch_key, (None, ''))
        relative_patch = patch_path.relative_to(shelf_root).as_posix()
        relative_metadata = (
            metadata_path.relative_to(shelf_root).as_posix() if metadata_path is not None else None
        )
        rendered_description = description or _default_entry_description(patch_path)
        changed_paths = _extract_patch_paths(_read_text(patch_path))
        entries.append(
            IdeShelfEntry(
                patch_path=patch_path.resolve(),
                patch_relative_path=relative_patch,
                metadata_path=metadata_path.resolve() if metadata_path is not None else None,
                metadata_relative_path=relative_metadata,
                description=rendered_description,
                changed_paths=changed_paths,
            )
        )
    return tuple(entries)


def _load_metadata_by_patch(
    project_root: Path,
    shelf_root: Path,
) -> Dict[Path, Tuple[Optional[Path], str]]:
    payload: Dict[Path, Tuple[Optional[Path], str]] = {}
    for metadata_path in sorted(shelf_root.rglob('*.xml'), key=lambda path: path.as_posix()):
        patch_path, description = _parse_shelf_metadata(metadata_path, project_root)
        if patch_path is None:
            continue
        payload[patch_path.resolve()] = (metadata_path.resolve(), description)
    return payload


def _parse_shelf_metadata(
    metadata_path: Path,
    project_root: Path,
) -> Tuple[Optional[Path], str]:
    try:
        root = ET.parse(str(_normalize_long_path(metadata_path))).getroot()  # noqa: S314
    except (ET.ParseError, OSError):
        return None, ''
    patch_token = ''
    description = ''
    for option in root.findall('.//option'):
        name = str(option.attrib.get('name', '') or '').strip()
        value = str(option.attrib.get('value', '') or '').strip()
        if name == 'PATH':
            patch_token = value
            continue
        if name == 'DESCRIPTION':
            description = value
    if not patch_token:
        return None, description
    resolved = _resolve_project_path(project_root, patch_token)
    return resolved, description


def _resolve_project_path(project_root: Path, raw_path: str) -> Optional[Path]:
    token = str(raw_path or '').strip()
    if not token:
        return None
    if token.startswith(_PROJECT_DIR_TOKEN):
        return (project_root / token[len(_PROJECT_DIR_TOKEN) :]).resolve()
    candidate = Path(token).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    return (project_root / candidate).resolve()


def _default_entry_description(patch_path: Path) -> str:
    if patch_path.name == 'shelved.patch':
        return patch_path.parent.name
    return patch_path.stem


def _extract_patch_paths(patch_text: str) -> Tuple[str, ...]:
    paths: List[str] = []
    seen = set()
    for raw_line in patch_text.splitlines():
        line = raw_line.strip()
        candidate = _patch_line_candidate(line)
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        paths.append(candidate)
    return tuple(paths)


def _patch_line_candidate(line: str) -> str:
    if line.startswith('diff --git '):
        parts = line.split()
        if len(parts) >= _PATCH_DIFF_MIN_PARTS:
            target = parts[3]
            if target.startswith('b/'):
                return target[2:]
            source = parts[2]
            if source.startswith('a/'):
                return source[2:]
    if line.startswith('Index: '):
        return line[len('Index: ') :].strip()
    return ''


def _resolve_recovery_target(
    root: Path,
    *,
    status: PrimaryWorktreeStatus,
    branch_name: Optional[object],
    target_path: Optional[Path],
    base_ref: Optional[str],
) -> Tuple[str, Path, Optional[TaskWorktreeBootstrapResult]]:
    current_root = status.current_worktree.path.resolve()
    current_branch = str(status.current_worktree.branch or '').strip()
    resolved_target_path = Path(target_path).resolve() if target_path is not None else None
    if (
        not branch_name
        and not status.primary_is_current
        and current_branch.startswith('task/')
        and (resolved_target_path is None or _same_path(resolved_target_path, current_root))
    ):
        return current_branch, current_root, None
    task_branch = _resolve_recovery_task_branch(status, requested=branch_name)
    bootstrap = ensure_task_worktree(
        root,
        branch_name=task_branch,
        current_root=status.current_worktree.path,
        target_path=resolved_target_path,
        base_ref=base_ref,
        expected_primary_branch=status.expected_branch,
        repair_primary=False,
    )
    return bootstrap.task_branch, bootstrap.worktree_path.resolve(), bootstrap


def _resolve_recovery_task_branch(
    status: PrimaryWorktreeStatus,
    *,
    requested: Optional[object],
) -> str:
    token = str(requested or '').strip()
    if token:
        return normalize_task_branch_name(token)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    current_branch = str(status.current_worktree.branch or '').strip()
    if current_branch and current_branch != status.expected_branch:
        suffix = _safe_branch_suffix(current_branch)
        return normalize_task_branch_name('ide-shelf-recover-{0}-{1}'.format(suffix, stamp))
    return normalize_task_branch_name('ide-shelf-recover-{0}'.format(stamp))


def _safe_branch_suffix(branch_name: str) -> str:
    pieces = []
    for char in str(branch_name or ''):
        if char.isalnum() or char in ('-', '_'):
            pieces.append(char.lower())
            continue
        pieces.append('-')
    token = ''.join(pieces).strip('-')
    return token or 'ide-shelf'


def _build_recovery_id(
    status: PrimaryWorktreeStatus,
    *,
    entries: Tuple[IdeShelfEntry, ...],
) -> str:
    stamp = datetime.now(timezone.utc).strftime(_RECOVERY_STAMP_FORMAT)
    seed = _build_recovery_seed(status, entries=entries)
    digest = hashlib.blake2s(
        seed.encode('utf-8'),
        digest_size=_RECOVERY_DIGEST_BYTES,
    ).hexdigest()
    return '{0}-{1}-{2}'.format(_RECOVERY_ID_PREFIX, digest, stamp)


def _build_recovery_seed(
    status: PrimaryWorktreeStatus,
    *,
    entries: Tuple[IdeShelfEntry, ...],
) -> str:
    current_branch = str(status.current_worktree.branch or '').strip()
    if current_branch and current_branch != status.expected_branch:
        return current_branch
    if entries:
        return entries[0].description
    return status.current_root.as_posix()


def _worktree_has_non_shelf_changes(root: Path) -> bool:
    status_lines = _git_lines(root, ['status', '--porcelain', '--untracked-files=all'])
    for line in status_lines:
        if _status_line_targets_only_shelf(line):
            continue
        return True
    return False


def _status_line_targets_only_shelf(line: str) -> bool:
    payload = str(
        line[_PORCELAIN_STATUS_PATH_OFFSET:] if len(line) > _PORCELAIN_STATUS_PATH_OFFSET else ''
    ).strip()
    if not payload:
        return False
    candidates = [token.strip().strip('"').replace('\\', '/') for token in payload.split(' -> ')]
    if not candidates:
        return False
    for candidate in candidates:
        if candidate == '.idea/shelf' or candidate.startswith('.idea/shelf/'):
            continue
        return False
    return True


def _git_apply_bytes(root: Path, patch_bytes: bytes) -> None:
    if not patch_bytes:
        return
    git_executable = shutil.which('git')
    if not git_executable:
        raise RuntimeError('Git executable not found on PATH.')
    result = subprocess.run(  # noqa: S603
        [git_executable, 'apply', '--3way', '--allow-empty', '--whitespace=nowarn', '-'],
        cwd=str(root),
        env=dict(os.environ),
        check=False,
        input=patch_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode == 0:
        return
    detail = decode_external_text(result.stderr or result.stdout or b'').strip()
    message = 'Failed to apply recovered IDE shelf patch: {0}'.format(detail or 'unknown')
    raise RuntimeError(message)


def _git_lines(root: Path, args: List[str]) -> Tuple[str, ...]:
    result = run_command(
        ['git', *args],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Git command failed ({0}): {1}'.format(' '.join(args), detail or 'unknown')
        raise RuntimeError(message)
    return tuple(
        line.rstrip('\n') for line in str(result.stdout or '').splitlines() if line.strip()
    )


def _combine_paths(*groups: Tuple[str, ...]) -> List[str]:
    combined: List[str] = []
    seen = set()
    for group in groups:
        for path in group:
            token = str(path or '').strip()
            if not token or token in seen:
                continue
            seen.add(token)
            combined.append(token)
    return combined


def _same_path(left: Path, right: Path) -> bool:
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))


def _copytree_long_path(source: Path, destination: Path) -> None:
    normalized_source = _normalize_long_path(source)
    if not normalized_source.is_dir():
        message = 'Source tree not found: {0}'.format(source.as_posix())
        raise FileNotFoundError(message)
    _mkdir_long_path(destination, parents=True, exist_ok=False)
    for entry in normalized_source.iterdir():
        source_entry = source / entry.name
        destination_entry = destination / entry.name
        if _normalize_long_path(source_entry).is_dir():
            _copytree_long_path(source_entry, destination_entry)
            continue
        _copy_file_long_path(source_entry, destination_entry)
    with suppress(OSError):
        shutil.copystat(
            str(normalized_source),
            str(_normalize_long_path(destination)),
        )


def _copy_file_long_path(source: Path, destination: Path) -> None:
    _mkdir_long_path(destination.parent, parents=True, exist_ok=True)
    shutil.copy2(
        str(_normalize_long_path(source)),
        str(_normalize_long_path(destination)),
    )


def _mkdir_long_path(path: Path, *, parents: bool, exist_ok: bool) -> None:
    _normalize_long_path(path).mkdir(parents=parents, exist_ok=exist_ok)


def _normalize_long_path(path: Path) -> Path:
    if os.name != 'nt':
        return path
    path_str = str(path)
    if path_str.startswith('\\\\?\\'):
        return path
    if path.is_absolute() and len(path_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return path
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    resolved_str = str(resolved)
    if resolved_str.startswith('\\\\?\\'):
        return resolved
    if len(resolved_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return resolved
    if resolved_str.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + resolved_str.lstrip('\\'))
    return Path('\\\\?\\' + resolved_str)


def _read_bytes(path: Path) -> bytes:
    return _normalize_long_path(path).read_bytes()


def _read_text(path: Path) -> str:
    return read_text(_normalize_long_path(path), encoding='utf-8')
