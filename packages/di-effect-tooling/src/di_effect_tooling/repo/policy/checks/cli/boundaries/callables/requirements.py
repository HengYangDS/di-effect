"""`require_callable` boundary CLI.

Responsibility: enforce canonical `require_callable` usage in package adapter/plugin surfaces.
Usage: invoke via `di-effect repo check boundaries require-callable`.
Boundary: scans package source files and emits check reports only; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.paths.packages import iter_package_dirs
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_TARGET_FILENAMES = (
    'adapters.py',
    'contracts.py',
    'plugins.py',
)
_CALLABLE_PATTERN = re.compile(r'\bcallable\s*\(')
CHECK_TITLE = 'Require callable'
CHECK_HINT = 'use di_effect_core.optional.core.require_callable for callability checks'
CHECK_USAGE = build_command_plane_tool_text('repo.check.boundaries.require-callable')
CHECK_DESCRIPTION = 'Enforce require_callable usage in adapters/plugins.'
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=CHECK_USAGE,
    help=CHECK_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Enforce require_callable usage in adapters/plugins."""
    prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _CHECK.run(argv=(), usage=CHECK_USAGE)


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_targets(root: Path) -> Iterable[Path]:
    targets: list[Path] = []
    for package_dir in iter_package_dirs(root):
        for filename in _TARGET_FILENAMES:
            targets.extend(iter_paths_by_glob(package_dir, [filename]))
    return targets


def _scan_file(path: Path) -> list[tuple[int, str]]:
    try:
        lines = read_lines(path, encoding='utf-8')
    except UnicodeDecodeError:
        lines = read_lines(path, encoding='utf-8', errors='ignore')
    hits: list[tuple[int, str]] = []
    for idx, line in enumerate(lines, start=1):
        if _CALLABLE_PATTERN.search(line):
            hits.append((idx, line.rstrip()))
    return hits


def _collect_issues(root: Path) -> list[str]:
    issues: list[str] = []
    for path in _iter_targets(root):
        for line_no, line in _scan_file(path):
            issues.append(f'{path.relative_to(root).as_posix()}:{line_no}: {line}')
    return issues


_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    hint=CHECK_HINT,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)

# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
