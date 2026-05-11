"""Scoped target-file helpers for repo policy tooling.

Responsibility: persist large scoped target lists and reload them for CLI surfaces.
Usage: import from policy step builders or entrypoints that need `--targets-file`.
Boundary: small file I/O only; target resolution and command execution stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SCOPED_TARGETS_DIR = Path('var/cache/policy/scoped_targets')
_NON_ALNUM_RE = re.compile(r'[^a-z0-9]+')

# ============================================================================
# Public API
# ============================================================================


def write_scoped_targets_file(
    root: Path,
    *,
    label: str,
    targets: Sequence[str],
) -> Path:
    """Write one newline-delimited scoped target file and return its repo-relative path."""
    path = SCOPED_TARGETS_DIR / f'{_slug(label)}.txt'
    absolute = root / path
    lines = [str(item).strip() for item in targets if str(item).strip()]
    write_text_path(
        absolute,
        ''.join(f'{item}\n' for item in lines),
        encoding='utf-8',
    )
    return path


def read_scoped_targets_file(path: Path) -> List[str]:
    """Read one newline-delimited scoped target file."""
    try:
        lines = read_lines(path, errors='ignore')
    except FileNotFoundError:
        return []
    return [line.strip() for line in lines if line.strip()]


def merge_scoped_target_strings(
    targets: Optional[Iterable[str]],
    *,
    targets_file: Optional[Path] = None,
    root: Optional[Path] = None,
) -> List[str]:
    """Merge direct string targets with optional scoped-target file content."""
    merged: List[str] = []
    seen: Set[str] = set()
    for raw in targets or ():
        _append_unique(merged, seen, str(raw or '').strip())
    normalized_targets_file = _normalize_targets_file(targets_file)
    if normalized_targets_file is not None:
        scoped_root = _resolve_scoped_targets_root(
            normalized_targets_file,
            root=root,
        )
        for raw in read_scoped_targets_file(normalized_targets_file):
            if not _path_token_exists(scoped_root, raw):
                continue
            _append_unique(merged, seen, raw)
    return merged


def merge_scoped_target_paths(
    paths: Optional[Iterable[Path]],
    *,
    targets_file: Optional[Path] = None,
    root: Optional[Path] = None,
) -> List[Path]:
    """Merge direct path args with optional scoped-target file content."""
    merged: List[Path] = []
    seen: Set[str] = set()
    for raw in paths or ():
        _append_unique_path(merged, seen, Path(raw))
    normalized_targets_file = _normalize_targets_file(targets_file)
    if normalized_targets_file is not None:
        scoped_root = _resolve_scoped_targets_root(
            normalized_targets_file,
            root=root,
        )
        for token in read_scoped_targets_file(normalized_targets_file):
            if not _path_token_exists(scoped_root, token):
                continue
            _append_unique_path(merged, seen, Path(token))
    return merged


def apply_scoped_target_paths(
    args: object,
    *,
    merge_target_paths: Callable[..., List[Path]] = merge_scoped_target_paths,
) -> object:
    """Apply scoped-target file expansion to one prepared CLI payload."""
    runtime_args = require_runtime_namespace(args)
    runtime_args.paths = merge_target_paths(
        getattr(runtime_args, 'paths', None),
        targets_file=getattr(runtime_args, 'targets_file', None),
    )
    return runtime_args


def apply_scoped_target_strings(
    args: object,
    *,
    merge_target_strings: Callable[..., List[str]] = merge_scoped_target_strings,
) -> object:
    """Apply scoped-target file expansion to string path arguments."""
    runtime_args = require_runtime_namespace(args)
    runtime_args.paths = merge_target_strings(
        getattr(runtime_args, 'paths', None),
        targets_file=getattr(runtime_args, 'targets_file', None),
    )
    return runtime_args


# ============================================================================
# Private Helpers
# ============================================================================


def _slug(label: str) -> str:
    token = _NON_ALNUM_RE.sub('_', str(label).strip().lower()).strip('_')
    return token or 'targets'


def _append_unique(targets: List[str], seen: Set[str], value: str) -> None:
    if not value or value in seen:
        return
    seen.add(value)
    targets.append(value)


def _append_unique_path(paths: List[Path], seen: Set[str], value: Path) -> None:
    token = value.as_posix()
    if not token or token in seen:
        return
    seen.add(token)
    paths.append(value)


def _normalize_targets_file(value: object) -> Optional[Path]:
    if isinstance(value, Path):
        return value
    if isinstance(value, str):
        token = value.strip()
        return None if not token else Path(token)
    return None


def _resolve_scoped_targets_root(targets_file: Path, *, root: Optional[Path] = None) -> Path:
    if root is not None:
        return Path(root).expanduser().resolve()
    scoped_targets_dir = targets_file.resolve().parent
    scoped_parts = SCOPED_TARGETS_DIR.parts
    if (
        len(scoped_targets_dir.parts) >= len(scoped_parts)
        and scoped_targets_dir.parts[-len(scoped_parts) :] == scoped_parts
    ):
        return scoped_targets_dir.parents[len(scoped_parts) - 1]
    return resolve_repo_root(targets_file)


def _path_token_exists(root: Path, token: str) -> bool:
    candidate = Path(token)
    if candidate.is_absolute():
        return candidate.exists()
    return (root / candidate).exists()
