"""Retired foundation module boundary check.

Responsibility: ensure the removed ``di_effect_foundation`` package cannot reappear.
Usage: invoke via `di-effect repo check portability module-boundary`.
Boundary: validates source-package absence only; import usage is checked separately.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Retired foundation module boundary'
CHECK_HINT = 'delete di_effect_foundation source trees; use Python 3.12 stdlib or canonical package modules directly'
CHECK_DESCRIPTION = 'Ensure the retired `di_effect_foundation` package is absent.'
DEFAULT_COMMAND = build_command_plane_tool_text('repo.check.portability.module-boundary')

# ============================================================================
# Private Helpers
# ============================================================================


def _retired_module_dirs(root: Path) -> tuple[Path, ...]:
    return tuple(
        sorted(
            src / 'di_effect_foundation'
            for src in package_src_paths(root)
            if (src / 'di_effect_foundation').exists()
        )
    )


def _summary_rows(root: Path) -> tuple[tuple[str, int], ...]:
    return (('Retired source directories', len(_retired_module_dirs(root))),)


def _collect_issues(root: Path) -> list[str]:
    return [
        f'retired_foundation_source:{path.relative_to(root).as_posix()}'
        for path in _retired_module_dirs(root)
    ]


# ============================================================================
# Module State
# ============================================================================

main = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    rows_provider=_summary_rows,
    hint=CHECK_HINT,
    usage=DEFAULT_COMMAND,
    description=CHECK_DESCRIPTION,
    resolve_root=repo_root,
)
