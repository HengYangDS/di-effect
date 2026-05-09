"""Real-file regression coverage for executable-surface alias shells."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import di_effect_tooling.repo.module_layout.checker as module_layout_checker
import di_effect_tooling.repo.module_layout.topology.targets.selection as module_layout_target_selection
import di_effect_tooling.repo.policy.checks.cli.layout.module_layout as check_module_layout

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the current repository root."""
    return Path(__file__).resolve().parents[4]


def _schema() -> dict:
    """Load the canonical module-layout schema."""
    return check_module_layout.runtime_load_schema(check_module_layout.SCHEMA_PATH)


def _is_alias_shell_issue(issue: str) -> bool:
    """Return whether one module-layout issue flags an executable alias shell."""
    return issue.startswith(
        (
            'do not alias imported',
            'do not bind main via alias assignment',
        )
    )


def _collect_alias_shell_issues(root: Path) -> List[str]:
    """Collect executable-surface alias-shell issues from tracked governed files."""
    issues: List[str] = []
    schema = _schema()
    for path in module_layout_target_selection.iter_module_layout_target_files(root, schema):
        rel_path = path.relative_to(root).as_posix()
        file_issues, _warnings = module_layout_checker.check_file(
            root,
            path,
            schema,
            targeted=False,
        )
        issues.extend(
            f'{rel_path}: {issue}' for issue in file_issues if _is_alias_shell_issue(issue)
        )
    return issues


# ============================================================================
# Tests
# ============================================================================


def test_tracked_executable_surfaces_avoid_alias_shells() -> None:
    assert _collect_alias_shell_issues(_repo_root()) == []
