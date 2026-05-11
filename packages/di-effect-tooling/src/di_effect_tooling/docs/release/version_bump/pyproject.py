"""Pyproject edit helpers for release documentation version bumps.

Responsibility: read, rewrite, and validate tracked `project.version` fields and dependency
entries in pyproject files.
Usage: import from the bump CLI or sibling version-bump planning modules.
Boundary: pyproject text I/O and mutation only; dependency-alignment policy and CLI messaging live
elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.text import require_section
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

from .config import PROJECT_VERSION_LINE_RE
from .dependencies import _dedupe_replacements

# ============================================================================
# Public API
# ============================================================================


def read_project_version(path: Path) -> str:
    """Return the `[project].version` value from one pyproject file."""
    lines = read_lines(path, encoding='utf-8')
    idx = _project_version_line_index(lines, path=path)
    match = PROJECT_VERSION_LINE_RE.match(lines[idx])
    if match is None:
        message = f'{path.as_posix()}: project version line must use version = "X.Y.Z" form'
        raise CLIError(message, exit_code=2)
    return match.group('version')


def write_project_version(path: Path, *, version: str) -> None:
    """Rewrite one `[project].version` value in place."""
    updated = render_updated_pyproject_content(path, version=version, dependency_replacements=())
    write_text_path(path, updated, encoding='utf-8', newline='\n')


def render_updated_pyproject_content(
    path: Path,
    *,
    version: Optional[str],
    dependency_replacements: Sequence[Tuple[str, str]],
) -> str:
    """Return updated pyproject text with any requested version and dependency edits applied."""
    content, lines = read_text_lines(path, encoding='utf-8')
    if version is not None:
        idx = _project_version_line_index(lines, path=path)
        match = PROJECT_VERSION_LINE_RE.match(lines[idx])
        if match is None:
            message = f'{path.as_posix()}: project version line must use version = "X.Y.Z" form'
            raise CLIError(message, exit_code=2)
        lines[idx] = '{}version = "{}"'.format(match.group('indent'), version)

    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'

    for old_requirement, new_requirement in _dedupe_replacements(dependency_replacements):
        old_token = f'"{old_requirement}"'
        if old_token not in updated:
            message = f'{path.as_posix()}: unable to locate dependency entry {old_requirement!r} for in-place update'
            raise CLIError(message, exit_code=2)
        updated = updated.replace(old_token, f'"{new_requirement}"')
    return updated


# ============================================================================
# Private Helpers
# ============================================================================


def _project_version_line_index(lines: Sequence[str], *, path: Path) -> int:
    try:
        start, end = require_section(list(lines), 'project')
    except ValueError as exc:
        message = f'{path.as_posix()}: missing [project] section'
        raise CLIError(message, exit_code=2) from exc
    for idx in range(start + 1, end):
        if lines[idx].lstrip().startswith('version ='):
            return idx
    message = f'{path.as_posix()}: missing [project].version field'
    raise CLIError(message, exit_code=2)
