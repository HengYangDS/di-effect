"""Tools state residue check.

Responsibility: detect tool state and cache directories that leaked under `tools/`.
Usage: invoke via `di-effect repo check runtime tools-state`.
Boundary: scans tracked paths only; it does not move or delete runtime state.
"""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Tuple
from typing_extensions import Protocol
from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.paths import stable_paths
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Private Helpers
# ============================================================================


class _ToolsStatePolicy(Protocol):
    state_patterns: Tuple[str, ...]
    cache_patterns: Tuple[str, ...]


def _tools_policy() -> _ToolsStatePolicy:
    root = repo_root()
    os.environ.setdefault(
        'DI_EFFECT_ARTIFACT_POLICY_PATH',
        str((root / '.config' / 'tooling' / 'repo' / 'artifacts.toml').resolve()),
    )
    from di_effect_tooling.artifacts.policy import TOOLS_POLICY

    return TOOLS_POLICY


def _collect_issues(root: Path) -> List[str]:
    tools_policy = _tools_policy()
    state_targets = stable_paths(iter_paths_by_root_glob(root, tools_policy.state_patterns))
    cache_targets = stable_paths(iter_paths_by_root_glob(root, tools_policy.cache_patterns))
    issues = [f'tool state: {path.relative_to(root).as_posix()}' for path in state_targets]
    issues.extend(f'tool cache: {path.relative_to(root).as_posix()}' for path in cache_targets)
    return issues


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    'Tools state',
    collect_issues=_collect_issues,
    usage=build_command_plane_tool_text('repo.check.runtime.tools-state'),
    description='Detect tool state and cache directories that leaked under tools/.',
    hint='move tool state under var/tools and remove tool cache directories from tools/',
    issue_title='Unexpected entries',
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
