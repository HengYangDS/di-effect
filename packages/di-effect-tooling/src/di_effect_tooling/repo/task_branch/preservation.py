"""Task-branch preservation storage inspection and GC.

Responsibility: inspect and safely clean duplicate off-repo task-branch preservation bundles.
Usage: import from task-branch CLI surfaces and read-only coordination projections.
Boundary: only duplicate task/head preservation entries are removable; unique evidence is retained.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

_BRANCH_CLEANUP_PREFIX = 'branch-cleanup-'

# ============================================================================
# Public API
# ============================================================================


@frozen
class PreservationGcResult:
    """Preservation GC inspection and optional apply result."""

    preservation_root: Path
    present: bool
    apply: bool
    total_size_bytes: int
    batch_count: int
    task_entry_count: int
    unique_task_head_count: int
    duplicate_task_head_group_count: int
    duplicate_task_entry_count: int
    reclaimable_duplicate_bytes: int
    planned_removals: Tuple['_PreservationDuplicateRemoval', ...]
    removed_task_dirs: Tuple[Path, ...]
    removed_empty_batches: Tuple[Path, ...]

    def to_dict(self) -> Mapping[str, object]:
        """Return a JSON-serializable result payload."""
        return {
            'preservation_root': self.preservation_root.as_posix(),
            'present': bool(self.present),
            'apply': bool(self.apply),
            'total_size_bytes': int(self.total_size_bytes),
            'batch_count': int(self.batch_count),
            'task_entry_count': int(self.task_entry_count),
            'unique_task_head_count': int(self.unique_task_head_count),
            'duplicate_task_head_group_count': int(self.duplicate_task_head_group_count),
            'duplicate_task_entry_count': int(self.duplicate_task_entry_count),
            'reclaimable_duplicate_bytes': int(self.reclaimable_duplicate_bytes),
            'planned_removals': [
                {
                    'batch_name': item.batch_name,
                    'task_key': item.task_key,
                    'branch_head': item.branch_head,
                    'path': item.path.as_posix(),
                    'keep_path': item.keep_path.as_posix(),
                    'size_bytes': int(item.size_bytes),
                }
                for item in self.planned_removals
            ],
            'removed_task_dirs': [path.as_posix() for path in self.removed_task_dirs],
            'removed_empty_batches': [path.as_posix() for path in self.removed_empty_batches],
        }


def default_preservation_root(primary_root: Path) -> Path:
    """Return the conventional off-repo preservation root for one primary checkout."""
    root = Path(primary_root).resolve()
    return (root.parent / 'preservation-{}'.format(root.name)).resolve()


def inspect_preservation_gc(
    primary_root: Path,
    *,
    preservation_root: Optional[Path] = None,
) -> PreservationGcResult:
    """Inspect preservation storage and report duplicate task/head evidence."""
    return run_preservation_gc(
        primary_root,
        preservation_root=preservation_root,
        apply=False,
    )


def run_preservation_gc(
    primary_root: Path,
    *,
    preservation_root: Optional[Path] = None,
    apply: bool = False,
) -> PreservationGcResult:
    """Inspect preservation storage and optionally remove duplicate task/head evidence."""
    resolved_root = (
        Path(preservation_root).resolve()
        if preservation_root
        else default_preservation_root(primary_root)
    )
    if not resolved_root.is_dir():
        return PreservationGcResult(
            preservation_root=resolved_root,
            present=False,
            apply=bool(apply),
            total_size_bytes=0,
            batch_count=0,
            task_entry_count=0,
            unique_task_head_count=0,
            duplicate_task_head_group_count=0,
            duplicate_task_entry_count=0,
            reclaimable_duplicate_bytes=0,
            planned_removals=(),
            removed_task_dirs=(),
            removed_empty_batches=(),
        )

    batches = _batch_dirs(resolved_root)
    entries = _task_entries(batches)
    planned = _duplicate_removals(entries)
    removed_task_dirs: Tuple[Path, ...] = ()
    removed_empty_batches: Tuple[Path, ...] = ()
    if apply:
        removed_task_dirs = _remove_task_dirs(planned)
        removed_empty_batches = _remove_empty_batches(batches)

    duplicate_groups = _duplicate_group_count(entries)
    unique_count = len(_task_head_groups(entries))
    return PreservationGcResult(
        preservation_root=resolved_root,
        present=True,
        apply=bool(apply),
        total_size_bytes=directory_size_bytes(resolved_root),
        batch_count=len(_batch_dirs(resolved_root)),
        task_entry_count=len(_task_entries(_batch_dirs(resolved_root))),
        unique_task_head_count=unique_count,
        duplicate_task_head_group_count=duplicate_groups,
        duplicate_task_entry_count=len(planned),
        reclaimable_duplicate_bytes=sum(item.size_bytes for item in planned),
        planned_removals=tuple(planned),
        removed_task_dirs=removed_task_dirs,
        removed_empty_batches=removed_empty_batches,
    )


def directory_size_bytes(path: Path) -> int:
    """Return recursive file size for one local directory, ignoring unreadable entries."""
    root = Path(path)
    if not root.exists():
        return 0
    if root.is_file():
        try:
            return int(root.stat().st_size)
        except OSError:
            return 0
    total = 0
    for current_root, _dirs, files in os.walk(str(root)):
        for filename in files:
            try:
                total += int((Path(current_root) / filename).stat().st_size)
            except OSError:
                continue
    return total


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreservationTaskEntry:
    """One preserved task branch evidence directory."""

    batch_name: str
    task_key: str
    branch_head: str
    path: Path
    size_bytes: int


@frozen
class _PreservationDuplicateRemoval:
    """One duplicate preservation directory that can be removed."""

    batch_name: str
    task_key: str
    branch_head: str
    path: Path
    keep_path: Path
    size_bytes: int


def _batch_dirs(root: Path) -> Tuple[Path, ...]:
    return tuple(
        child
        for child in sorted(root.iterdir(), key=lambda item: item.name)
        if child.is_dir() and child.name.startswith(_BRANCH_CLEANUP_PREFIX)
    )


def _task_entries(batches: Sequence[Path]) -> Tuple[_PreservationTaskEntry, ...]:
    entries: List[_PreservationTaskEntry] = []
    for batch in batches:
        for child in sorted(batch.iterdir(), key=lambda item: item.name):
            if not child.is_dir():
                continue
            branch_head = _read_branch_head(child)
            entries.append(
                _PreservationTaskEntry(
                    batch_name=batch.name,
                    task_key=child.name,
                    branch_head=branch_head,
                    path=child.resolve(),
                    size_bytes=directory_size_bytes(child),
                )
            )
    return tuple(entries)


def _read_branch_head(task_dir: Path) -> str:
    path = task_dir / 'branch-head.txt'
    if not path.is_file():
        return ''
    try:
        return read_text(path, encoding='utf-8').strip()
    except OSError:
        return ''


def _duplicate_removals(
    entries: Sequence[_PreservationTaskEntry],
) -> Tuple[_PreservationDuplicateRemoval, ...]:
    planned: List[_PreservationDuplicateRemoval] = []
    for _key, grouped in sorted(_task_head_groups(entries).items(), key=lambda item: item[0]):
        if len(grouped) <= 1:
            continue
        ordered = sorted(grouped, key=lambda item: item.batch_name)
        keep = ordered[-1]
        for item in ordered[:-1]:
            planned.append(
                _PreservationDuplicateRemoval(
                    batch_name=item.batch_name,
                    task_key=item.task_key,
                    branch_head=item.branch_head,
                    path=item.path,
                    keep_path=keep.path,
                    size_bytes=item.size_bytes,
                )
            )
    return tuple(planned)


def _task_head_groups(
    entries: Sequence[_PreservationTaskEntry],
) -> Mapping[Tuple[str, str], Tuple[_PreservationTaskEntry, ...]]:
    groups: Dict[Tuple[str, str], List[_PreservationTaskEntry]] = {}
    for item in entries:
        if not item.branch_head:
            continue
        key = (item.task_key, item.branch_head)
        groups.setdefault(key, []).append(item)
    return {key: tuple(value) for key, value in groups.items()}


def _duplicate_group_count(entries: Sequence[_PreservationTaskEntry]) -> int:
    return sum(1 for value in _task_head_groups(entries).values() if len(value) > 1)


def _remove_task_dirs(planned: Sequence[_PreservationDuplicateRemoval]) -> Tuple[Path, ...]:
    removed: List[Path] = []
    for item in planned:
        if not item.path.is_dir():
            continue
        shutil.rmtree(str(item.path))
        removed.append(item.path)
    return tuple(removed)


def _remove_empty_batches(batches: Sequence[Path]) -> Tuple[Path, ...]:
    removed: List[Path] = []
    for batch in batches:
        if not batch.is_dir():
            continue
        has_task_dirs = any(child.is_dir() for child in batch.iterdir())
        if has_task_dirs:
            continue
        shutil.rmtree(str(batch))
        removed.append(batch.resolve())
    return tuple(removed)
