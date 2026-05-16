"""Conservative worktree-residue cleanup runtime.

Responsibility: classify repo-named sibling directories and remove only low-risk empty residue.
Usage: import from the ``repo cleanup worktree-residue`` command surface and coordination tests.
Boundary: filesystem cleanup of safe sibling residue only; branch/worktree refs are never mutated.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.execution.timed import run_timed_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.runtime.process.snapshot import list_process_snapshot
from di_effect_tooling.repo.task_branch.preservation import default_preservation_root

# ============================================================================
# Types and Constants
# ============================================================================

WORKTREE_RESIDUE_SCHEMA_VERSION = 'di-effect.worktree-residue-cleanup.v1'
_CLASSIFICATION_PROTECTED = 'protected'
_CLASSIFICATION_REVIEW = 'review'
_CLASSIFICATION_SAFE_TO_DELETE = 'safe_to_delete'

# ============================================================================
# Public API
# ============================================================================


@frozen
class WorktreeResidueCleanupResult:
    """Conservative worktree-residue cleanup result."""

    primary_root: Path
    apply: bool
    entries: Tuple['_WorktreeResidueEntry', ...]
    removed_paths: Tuple[Path, ...]
    failed_removals: Tuple['_WorktreeResidueRemovalFailure', ...]

    @property
    def safe_to_delete_count(self) -> int:
        """Return the number of entries classified as safe to delete."""
        return _count_classification(self.entries, _CLASSIFICATION_SAFE_TO_DELETE)

    @property
    def review_count(self) -> int:
        """Return the number of entries classified as review-required."""
        return _count_classification(self.entries, _CLASSIFICATION_REVIEW)

    @property
    def protected_count(self) -> int:
        """Return the number of entries classified as protected."""
        return _count_classification(self.entries, _CLASSIFICATION_PROTECTED)

    @property
    def exit_code(self) -> int:
        """Return the process exit code for this result."""
        return 1 if self.failed_removals else 0

    def to_dict(self) -> Mapping[str, object]:
        """Return a JSON-serializable result payload."""
        return {
            'schema_version': WORKTREE_RESIDUE_SCHEMA_VERSION,
            'primary_root': self.primary_root.as_posix(),
            'apply': bool(self.apply),
            'entry_count': len(self.entries),
            'classification_counts': _classification_counts(self.entries),
            'safe_to_delete_count': self.safe_to_delete_count,
            'review_count': self.review_count,
            'protected_count': self.protected_count,
            'removed_count': len(self.removed_paths),
            'failed_removal_count': len(self.failed_removals),
            'entries': [entry.to_dict() for entry in self.entries],
            'removed_paths': [path.as_posix() for path in self.removed_paths],
            'failed_removals': [failure.to_dict() for failure in self.failed_removals],
            'policy': {
                'dry_run_default': True,
                'removes_only_classification': _CLASSIFICATION_SAFE_TO_DELETE,
                'mutates_worktree_refs': False,
                'mutates_branches': False,
                'removes_registered_worktrees': False,
                'removes_unregistered_git_directories': False,
            },
        }


def inspect_worktree_residue(primary_root: Path) -> WorktreeResidueCleanupResult:
    """Inspect worktree residue without removing anything."""
    return run_worktree_residue_cleanup(primary_root, apply=False)


def run_worktree_residue_cleanup(
    primary_root: Path,
    *,
    apply: bool = False,
) -> WorktreeResidueCleanupResult:
    """Inspect worktree residue and optionally remove safe empty sibling directories."""
    root = Path(primary_root).resolve()
    worktrees = _worktree_rows(root)
    process_commands = tuple(command for _pid, command in list_process_snapshot())
    entries = _audit_entries(root, worktrees, process_commands)
    removed_paths: Tuple[Path, ...] = ()
    failures: Tuple[_WorktreeResidueRemovalFailure, ...] = ()
    if apply:
        removed_paths, failures = _remove_safe_entries(entries)
    return WorktreeResidueCleanupResult(
        primary_root=root,
        apply=bool(apply),
        entries=entries,
        removed_paths=removed_paths,
        failed_removals=failures,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _WorktreeResidueEntry:
    """One protected worktree or sibling residue audit row."""

    path: Path
    classification: str
    kind: str
    reason: str
    branch: str = ''
    head: str = ''
    locked: bool = False
    locked_reason: str = ''
    git_checkout: bool = False
    empty: bool = False
    process_referenced: bool = False

    def to_dict(self) -> Mapping[str, object]:
        """Return a JSON-serializable entry payload."""
        return {
            'path': self.path.as_posix(),
            'classification': self.classification,
            'kind': self.kind,
            'reason': self.reason,
            'branch': self.branch,
            'head': self.head,
            'locked': bool(self.locked),
            'locked_reason': self.locked_reason,
            'git_checkout': bool(self.git_checkout),
            'empty': bool(self.empty),
            'process_referenced': bool(self.process_referenced),
        }


@frozen
class _WorktreeResidueRemovalFailure:
    """One failed safe residue removal."""

    path: Path
    error: str

    def to_dict(self) -> Mapping[str, object]:
        """Return a JSON-serializable failure payload."""
        return {
            'path': self.path.as_posix(),
            'error': self.error,
        }


@frozen
class _WorktreeRow:
    """Registered Git worktree metadata."""

    path: Path
    branch: str
    head: str
    locked: bool
    locked_reason: str


def _audit_entries(
    root: Path,
    worktrees: Sequence[_WorktreeRow],
    process_commands: Sequence[str],
) -> Tuple[_WorktreeResidueEntry, ...]:
    registered_paths = {_safe_resolve(row.path).as_posix() for row in worktrees}
    entries: List[_WorktreeResidueEntry] = []
    for row in worktrees:
        entries.append(_protected_entry(row))
    for path in _sibling_repo_named_dirs(root, registered_paths=registered_paths):
        entries.append(_sibling_entry(path, process_commands))
    return tuple(sorted(entries, key=lambda entry: (entry.classification, entry.path.as_posix())))


def _protected_entry(row: _WorktreeRow) -> _WorktreeResidueEntry:
    return _WorktreeResidueEntry(
        path=_safe_resolve(row.path),
        classification=_CLASSIFICATION_PROTECTED,
        kind='registered_worktree',
        reason='registered_git_worktree',
        branch=row.branch,
        head=row.head,
        locked=bool(row.locked),
        locked_reason=row.locked_reason,
        git_checkout=True,
        empty=False,
        process_referenced=False,
    )


def _sibling_entry(path: Path, process_commands: Sequence[str]) -> _WorktreeResidueEntry:
    resolved = _safe_resolve(path)
    git_checkout = _has_git_marker(resolved)
    empty = _is_empty_dir(resolved)
    process_referenced = _process_references_path(resolved, process_commands)
    if git_checkout:
        classification = _CLASSIFICATION_REVIEW
        reason = 'unregistered_git_directory'
    elif process_referenced:
        classification = _CLASSIFICATION_REVIEW
        reason = 'process_references_path'
    elif empty:
        classification = _CLASSIFICATION_SAFE_TO_DELETE
        reason = 'empty_non_git_sibling'
    else:
        classification = _CLASSIFICATION_REVIEW
        reason = 'non_git_sibling_not_empty'
    return _WorktreeResidueEntry(
        path=resolved,
        classification=classification,
        kind='sibling_residue',
        reason=reason,
        git_checkout=git_checkout,
        empty=empty,
        process_referenced=process_referenced,
    )


def _remove_safe_entries(
    entries: Sequence[_WorktreeResidueEntry],
) -> Tuple[Tuple[Path, ...], Tuple[_WorktreeResidueRemovalFailure, ...]]:
    removed: List[Path] = []
    failures: List[_WorktreeResidueRemovalFailure] = []
    for entry in entries:
        if entry.classification != _CLASSIFICATION_SAFE_TO_DELETE:
            continue
        try:
            entry.path.rmdir()
            removed.append(entry.path)
        except OSError as exc:
            failures.append(
                _WorktreeResidueRemovalFailure(
                    path=entry.path,
                    error=str(exc),
                )
            )
    return tuple(removed), tuple(failures)


def _sibling_repo_named_dirs(
    root: Path,
    *,
    registered_paths: Iterable[str],
) -> Tuple[Path, ...]:
    parent = root.resolve().parent
    registered = {str(item or '').strip() for item in registered_paths if str(item or '').strip()}
    preservation_name = default_preservation_root(root).name
    rows = []
    for child in sorted(parent.glob('{}*'.format(root.name)), key=lambda item: item.name):
        if not child.is_dir():
            continue
        resolved = _safe_resolve(child).as_posix()
        if resolved in registered:
            continue
        if child.name == preservation_name:
            continue
        rows.append(_safe_resolve(child))
    return tuple(rows)


def _worktree_rows(root: Path) -> Tuple[_WorktreeRow, ...]:
    rows = _parse_worktree_porcelain(_git_command(root, ('worktree', 'list', '--porcelain')))
    if rows:
        return rows
    return (
        _WorktreeRow(
            path=root,
            branch='',
            head='',
            locked=False,
            locked_reason='',
        ),
    )


def _parse_worktree_porcelain(output: str) -> Tuple[_WorktreeRow, ...]:
    rows: List[_WorktreeRow] = []
    current: Dict[str, object] = {}
    for raw_line in str(output or '').splitlines():
        line = raw_line.strip()
        if not line:
            _append_worktree_row(rows, current)
            current = {}
            continue
        if line.startswith('worktree '):
            _append_worktree_row(rows, current)
            current = {'path': line[len('worktree ') :].strip()}
        elif line.startswith('HEAD '):
            current['head'] = line[len('HEAD ') :].strip()[:12]
        elif line.startswith('branch '):
            current['branch'] = _short_branch(line[len('branch ') :].strip())
        elif line == 'locked':
            current['locked'] = True
        elif line.startswith('locked '):
            current['locked'] = True
            current['locked_reason'] = line[len('locked ') :].strip()
    _append_worktree_row(rows, current)
    return tuple(rows)


def _append_worktree_row(rows: List[_WorktreeRow], current: Mapping[str, object]) -> None:
    path = str(current.get('path') or '').strip()
    if not path:
        return
    rows.append(
        _WorktreeRow(
            path=Path(path),
            branch=str(current.get('branch') or ''),
            head=str(current.get('head') or ''),
            locked=bool(current.get('locked')),
            locked_reason=str(current.get('locked_reason') or ''),
        )
    )


def _has_git_marker(path: Path) -> bool:
    return (path / '.git').exists()


def _is_empty_dir(path: Path) -> bool:
    try:
        next(path.iterdir())
    except StopIteration:
        return True
    except OSError:
        return False
    return False


def _process_references_path(path: Path, process_commands: Sequence[str]) -> bool:
    text = path.as_posix()
    return any(text in str(command or '') for command in process_commands)


def _classification_counts(entries: Sequence[_WorktreeResidueEntry]) -> Mapping[str, int]:
    return _counts(entry.classification for entry in entries)


def _count_classification(entries: Sequence[_WorktreeResidueEntry], classification: str) -> int:
    return sum(1 for entry in entries if entry.classification == classification)


def _counts(values: Iterable[str]) -> Mapping[str, int]:
    counts: Dict[str, int] = {}
    for value in values:
        key = str(value or 'unknown')
        counts[key] = counts.get(key, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _short_branch(value: str) -> str:
    prefix = 'refs/heads/'
    return value[len(prefix) :] if value.startswith(prefix) else value


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _git_command(root: Path, args: Sequence[str]) -> str:
    command = ['git', '-C', root.as_posix()]
    command.extend(args)
    result = run_timed_command(command, timeout=10, encoding='utf-8')
    if command_exit_code(result) != 0 or result.timed_out:
        return ''
    return command_stdout(result)
