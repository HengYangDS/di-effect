"""`require_callable` boundary CLI.

Responsibility: enforce canonical `require_callable` usage in package adapter/plugin surfaces.
Usage: invoke via `di-effect repo check boundaries require-callable`.
Boundary: scans package source files and emits check reports only; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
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

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_targets(root: Path) -> Iterable[Path]:
    targets: List[Path] = []
    for package_dir in iter_package_dirs(root):
        for filename in _TARGET_FILENAMES:
            targets.extend(iter_paths_by_glob(package_dir, [filename]))
    return targets


def _scan_file(path: Path) -> List[Tuple[int, str]]:
    try:
        lines = read_lines(path, encoding='utf-8')
    except UnicodeDecodeError:
        lines = read_lines(path, encoding='utf-8', errors='ignore')
    hits: List[Tuple[int, str]] = []
    for idx, line in enumerate(lines, start=1):
        if _CALLABLE_PATTERN.search(line):
            hits.append((idx, line.rstrip()))
    return hits


def _collect_issues(root: Path) -> List[str]:
    issues: List[str] = []
    for path in _iter_targets(root):
        for line_no, line in _scan_file(path):
            issues.append(f'{path.relative_to(root).as_posix()}:{line_no}: {line}')
    return issues


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    hint=CHECK_HINT,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)


main = issue_check_main(lambda: CLI_CHECK)
