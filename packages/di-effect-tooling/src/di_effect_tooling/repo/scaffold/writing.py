"""Scaffold file writing primitives.

Responsibility: apply common overwrite, newline, and write reporting behavior for scaffold targets.
Usage: scaffold commands pass semantic target lists to `write_scaffold_targets`.
Boundary: filesystem writes only; target discovery and template rendering stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

from di_effect_foundation.runtime.attrs import frozen
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Types and Constants
# ============================================================================

_Emit = Callable[[str], None]

# ============================================================================
# Public API
# ============================================================================


@frozen
class ScaffoldTarget:
    """One scaffold file target."""

    path: Path
    content: str


def write_scaffold_targets(
    targets: Sequence[ScaffoldTarget],
    *,
    root: Path,
    overwrite: bool,
    emit: _Emit,
) -> int:
    """Write scaffold targets with shared overwrite protection and reporting."""
    existing = [target.path for target in targets if target.path.exists()]
    if existing and not overwrite:
        emit('Scaffold already exists. Use --overwrite to replace:')
        for path in existing:
            emit(f'  {format_path(path, root)}')
        return 1
    for target in targets:
        _write_target(target, root=root, emit=emit)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _write_target(target: ScaffoldTarget, *, root: Path, emit: _Emit) -> None:
    write_text_path(
        target.path,
        _ensure_newline(target.content),
        encoding='utf-8',
        newline='\n',
    )
    emit(f'Wrote: {format_path(target.path, root)}')


def _ensure_newline(content: str) -> str:
    if not content:
        return ''
    return content if content.endswith('\n') else content + '\n'
