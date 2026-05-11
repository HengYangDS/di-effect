"""Skill-activation module-layout front-door policy helpers.

Responsibility: enforce that skills covering governed Python paths project module-layout gates.
Usage: import from skill-activation contract validation.
Boundary: skill contract policy only; policy loading and repo path closure stay in model contracts.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping

from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_LAYOUT_GOVERNED_PROBE_PATHS = (
    '.githooks/pre-commit',
    'examples/module_layout_probe.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/checker.py',
    'packages/module_layout_probe/src/module_layout_probe/__init__.py',
    'tests/unit/module_layout_probe/test_contract.py',
    'tools/module_layout_probe.py',
)
_MODULE_LAYOUT_POST_CHECK_COMMAND_GROUPS = (
    (
        build_command_plane_tool_text('repo.normalize.module-layout', '--apply', '--changed-only'),
        build_command_plane_tool_text('repo.normalize.module-layout', '--all'),
    ),
    (
        build_command_plane_tool_text('repo.check.layout.governed-python', '--changed-only'),
        build_command_plane_tool_text('repo.check.layout.governed-python'),
    ),
    (
        build_command_plane_tool_text('repo.check.layout.python-blank-lines', '--changed-only'),
        build_command_plane_tool_text('repo.check.layout.python-blank-lines'),
    ),
    (
        build_command_plane_tool_text(
            'repo.check.layout.module-layout',
            '--changed-only',
            '--no-cache',
        ),
        'DI_EFFECT_MODULE_LAYOUT_FULL=1 {}'.format(
            build_command_plane_tool_text('repo.check.layout.module-layout', '--no-cache')
        ),
    ),
)

# ============================================================================
# Public API
# ============================================================================


def collect_module_layout_front_door_issues(
    row: Mapping[str, object],
    *,
    skill_name: str,
    policy_path: Path,
) -> List[str]:
    """Collect missing module-layout front-door commands for governed Python scopes."""
    if not _row_covers_module_layout_governed_python(row):
        return []
    post_checks = row.get('post_checks')
    post_check_values = set(post_checks) if isinstance(post_checks, tuple) else set()
    issues: List[str] = []
    for command_group in _MODULE_LAYOUT_POST_CHECK_COMMAND_GROUPS:
        if post_check_values.intersection(command_group):
            continue
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract {skill_name!r} covers governed Python module-layout paths '
            f'but missing one required post_check command from {command_group!r}'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _row_covers_module_layout_governed_python(row: Mapping[str, object]) -> bool:
    path_globs = row.get('path_globs')
    if not isinstance(path_globs, tuple):
        return False
    patterns = tuple(text_token(pattern) for pattern in path_globs if text_token(pattern))
    return any(
        matches_any_path_glob(probe_path, patterns)
        for probe_path in _MODULE_LAYOUT_GOVERNED_PROBE_PATHS
    )
