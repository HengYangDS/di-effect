"""Check execution-surface private-access policy.

Responsibility: expose execution-surface private-access validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.execution_surface_private_access import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.execution_surface_private_access import (
    collect_execution_surface_private_access_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = build_command_plane_tool_text(
    'repo.check.boundaries.execution-surface-private-access', '[PATH ...]'
)
CHECK_DESCRIPTION = (
    'Fail on cross-module execution-surface private-symbol imports outside allowlist.'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path, paths: Sequence[str]) -> Sequence[str]:
    requested_paths = tuple(Path(path) for path in paths)
    return collect_execution_surface_private_access_issues(root, requested_paths or None)


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues_with_args=_collect_issues,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
    allow_positional_args=True,
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
