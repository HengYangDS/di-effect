"""INI syntax policy CLI.

Responsibility: validate INI/CFG files can be parsed by the standard config parser.
Usage: invoke via ``di-effect repo check config ini-syntax`` from hooks or focused checks.
Boundary: INI/CFG syntax validation only; formatting stays with the configured formatter hook.
"""

# ============================================================================
# Imports
# ============================================================================

import configparser
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Union

from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import open_text
from di_effect_tooling.cli.reporting.checks.issue_check_apps import root_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.config.layout_policy import CONFIG_INI_SYNTAX_SKIP_DIRS
from di_effect_tooling.repo.config.layout_policy import CONFIG_INI_SYNTAX_SKIP_PATHS
from di_effect_tooling.repo.config.layout_policy import CONFIG_INI_SYNTAX_SUFFIXES
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_INI_SUFFIXES = tuple(str(item).lower() for item in CONFIG_INI_SYNTAX_SUFFIXES)
_SKIP_DIRS = frozenset(str(item) for item in CONFIG_INI_SYNTAX_SKIP_DIRS)
_SKIP_PATHS = frozenset(str(item) for item in CONFIG_INI_SYNTAX_SKIP_PATHS)

# ============================================================================
# CLI
# ============================================================================

_INI_PATHS_ARGUMENT = typer.Argument(None, help='INI/CFG files or directories.')

# ============================================================================
# Public API
# ============================================================================


def collect_ini_syntax_issues(
    root: Path,
    paths: Optional[Sequence[Union[Path, str]]] = None,
) -> List[str]:
    """Collect INI/CFG parser issues for one repository root."""
    issues: List[str] = []
    for path in _iter_ini_paths(root, paths):
        try:
            _parse_ini_file(path)
        except configparser.Error as exc:
            issues.append(f'{format_path(path, root, resolve=True)}: {exc}')
        except OSError as exc:
            issues.append(f'{format_path(path, root, resolve=True)}: {exc}')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_ini_paths(root: Path, paths: Optional[Sequence[Union[Path, str]]]) -> Iterable[Path]:
    if paths:
        for raw_path in paths:
            selected = raw_path if isinstance(raw_path, Path) else Path(str(raw_path))
            candidate = selected if selected.is_absolute() else root / selected
            yield from _iter_ini_path(root, candidate)
        return
    yield from _iter_ini_path(root, root)


def _iter_ini_path(root: Path, path: Path) -> Iterable[Path]:
    if path.is_file():
        if path.suffix.lower() in _INI_SUFFIXES and not _skip_path(root, path):
            yield path
        return
    if not path.is_dir():
        return
    for candidate in sorted(path.rglob('*')):
        if not candidate.is_file() or candidate.suffix.lower() not in _INI_SUFFIXES:
            continue
        if _skip_path(root, candidate):
            continue
        yield candidate


def _parse_ini_file(path: Path) -> None:
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    with open_text(path, encoding='utf-8') as handle:
        parser.read_file(handle, source=path.as_posix())


def _skip_path(root: Path, path: Path) -> bool:
    rel_path = format_path(path, root, resolve=True)
    if rel_path in _SKIP_PATHS:
        return True
    try:
        parts = path.resolve().relative_to(root.resolve()).parts
    except ValueError:
        parts = path.parts
    return any(part in _SKIP_DIRS for part in parts)


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK: RootIssueCheck
app = root_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Check INI/CFG syntax.',
    paths_argument=_INI_PATHS_ARGUMENT,
)
CLI_CHECK = RootIssueCheck(
    'INI syntax',
    collect_issues_with_args=collect_ini_syntax_issues,
    hint='repair the INI/CFG file or remove it from the governed hook scope',
    usage=build_command_plane_tool_text('repo.check.config.ini-syntax', '[PATH ...]'),
    description='validate INI/CFG files can be parsed by the standard config parser',
    allow_positional_args=True,
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
