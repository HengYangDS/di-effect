"""Block phase-selector residue in active autonomy execution surfaces."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Types and Constants
# ============================================================================

TARGET_PATHS = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/governance_cycle',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py',
    AUTONOMY_COMPOSE_REL,
    TOOLS_ENV_EXAMPLE_REL,
    '.config/env/tools/README.md',
    'justfile',
)
FORBIDDEN_TOKENS = (
    ('--phase', 'replace with --stage'),
    ('--cycle-phase', 'replace with --cycle-stage'),
    ('AUTONOMY_CYCLE_PHASE', 'replace with AUTONOMY_CYCLE_STAGE'),
    ('cycle_phase', 'replace with cycle_stage'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path, *, targets: Optional[Sequence[str]] = None) -> List[str]:
    selected_targets = tuple(targets or TARGET_PATHS)
    issues: List[str] = []
    for rel in selected_targets:
        path = root / rel
        source_paths = _target_source_paths(path)
        if not source_paths:
            issues.append(f'missing target path: {rel}')
            continue
        for source_path in source_paths:
            source_rel = source_path.relative_to(root).as_posix()
            for line_no, line in enumerate(read_lines(source_path, encoding='utf-8'), 1):
                for token, guidance in FORBIDDEN_TOKENS:
                    if token not in line:
                        continue
                    issues.append(f'{source_rel}:{line_no}: forbidden token "{token}" ({guidance})')
    return issues


def _target_source_paths(path: Path) -> List[Path]:
    if path.is_file():
        return [path]
    if not path.is_dir():
        return []
    found: List[Path] = []
    for source_path in sorted(path.rglob('*.py')):
        if '__pycache__' in source_path.parts:
            continue
        found.append(source_path)
    return found


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    'Phase selector residue',
    collect_issues=_collect_issues,
    hint='replace phase selectors with stage terminology in active autonomy execution surfaces',
    usage=build_command_plane_tool_text('repo.check.governance.phase-selector-residue'),
    description='Block phase-selector residue in active autonomy execution surfaces.',
)


main = issue_check_main(lambda: CLI_CHECK)
