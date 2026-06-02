"""Block historical second-authority and split-authority residue in active canonical surfaces."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from collections.abc import Iterable
from collections.abc import Sequence
from typing import Annotated

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Work-Tracking Convergence Residue'
CHECK_USAGE = build_command_plane_tool_text('repo.check.governance.work-tracking-convergence')
CHECK_DESCRIPTION = 'Block historical second-authority residue, split-authority residue, non-canonical MCP profile names, and delegated launcher residue in active canonical surfaces.'
CHECK_HINT = 'keep active canonical surfaces on control_plane/gitlab plus reconcile/projection only'
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}
TARGET_PATHS = (
    'AGENTS.md',
    'README.md',
    '.config/env/tools/README.md',
    '.config/tooling/control_plane',
    '.config/tooling/mcp',
    '.config/tooling/repo',
    'docs',
    'openspec/specs',
    'rules',
    'skills',
    'tools',
    'packages/di-effect-tooling/src/di_effect_tooling/mcp',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking',
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking',
)
_NONPRIMARY_PROVIDER_GUIDANCE = (
    'remove historical second-authority residue from active canonical surfaces'
)
_NONPRIMARY_PROVIDER_REGISTRY_GUIDANCE = (
    'declare allowed providers only; do not keep historical-provider registries'
)
_NONPRIMARY_PROVIDER_CLEANUP_GUIDANCE = (
    'do not carry historical cleanup toggles; delete the surface instead'
)
_SPLIT_AUTHORITY_GUIDANCE = 'use canonical single-master reconcile/projection terminology'
FORBIDDEN_PATHS = (
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/admin_recovery',
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/sync/dual_track.py',
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/sync/state_mirror.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/services/youtrack.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults/services/youtrack.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking/reporting/youtrack_channel',
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/env_contract/youtrack',
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks/providers/youtrack',
    'docs/api/_autosummary/di_effect_tooling.repo.tool_stack.defaults.services.youtrack.rst',
    'docs/api/_autosummary/di_effect_tooling.repo.work_tracking.reporting.youtrack_channel.rst',
    'docs/api/_autosummary/di_effect_tooling.repo.work_tracking.reporting.youtrack_channel.probe.rst',
    'tools/youtrack',
)
EXCLUDED_PATH_PREFIXES = (
    'docs/_generated/',
    'docs/api/',
    'docs/planning/archive/',
    'docs/planning/ecosystem/archive/',
    'docs/adr/archive/',
    'openspec/changes/archive/',
    'rules/lint/baselines/',
)
ALLOWED_SUFFIXES = ('.md', '.py', '.toml', '.json', '.yaml', '.yml', '.xml')
ALLOWLISTED_PATHS = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/work_tracking_convergence.py',
    }
)
FORBIDDEN_TOKENS = (
    ('youtrack', _NONPRIMARY_PROVIDER_GUIDANCE),
    ('retired' + ' provider', _NONPRIMARY_PROVIDER_GUIDANCE),
    ('retired' + '_provider', _NONPRIMARY_PROVIDER_GUIDANCE),
    ('retired' + ' = [', _NONPRIMARY_PROVIDER_REGISTRY_GUIDANCE),
    ('remove_' + 'retired_work_tracking_servers', _NONPRIMARY_PROVIDER_CLEANUP_GUIDANCE),
    ('dual-track', _SPLIT_AUTHORITY_GUIDANCE),
    ('dual_track', _SPLIT_AUTHORITY_GUIDANCE),
    ('state-mirror', _SPLIT_AUTHORITY_GUIDANCE),
    ('state_mirror', _SPLIT_AUTHORITY_GUIDANCE),
    ('agentic-team-' + 'gitlab', 'use canonical MCP profile agentic-team'),
    ('action_aliases', 'declare canonical launcher actions only'),
    ('forward_action', 'declare canonical launcher actions only'),
)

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
    """Block historical second-authority and split-authority residue."""
    prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return _CHECK.run(usage=CHECK_USAGE)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path, *, targets: Sequence[str] | None = None) -> list[str]:
    selected_targets = tuple(targets or TARGET_PATHS)
    issues = _collect_forbidden_path_issues(root)
    for source_path in _iter_target_source_paths(root, selected_targets):
        rel = source_path.relative_to(root).as_posix()
        if rel in ALLOWLISTED_PATHS:
            continue
        for line_no, line in enumerate(read_lines(source_path, encoding='utf-8'), 1):
            normalized = line.lower()
            for token, guidance in FORBIDDEN_TOKENS:
                if token not in normalized:
                    continue
                issues.append(f'{rel}:{line_no}: forbidden token "{token}" ({guidance})')
    return issues


def _collect_forbidden_path_issues(root: Path) -> list[str]:
    issues = []
    for rel in FORBIDDEN_PATHS:
        if (root / rel).exists():
            issues.append(f'forbidden_path_present:{rel}')
    return issues


def _iter_target_source_paths(root: Path, targets: Sequence[str]) -> Iterable[Path]:
    seen = set()
    for rel in targets:
        path = root / rel
        if path.is_file() and _is_scannable_source(path) and not _is_excluded_source(root, path):
            normalized = path.resolve()
            if normalized not in seen:
                seen.add(normalized)
                yield path
            continue
        if not path.is_dir():
            continue
        for source_path in sorted(path.rglob('*')):
            if not source_path.is_file() or not _is_scannable_source(source_path):
                continue
            if _is_excluded_source(root, source_path):
                continue
            normalized = source_path.resolve()
            if normalized in seen:
                continue
            seen.add(normalized)
            yield source_path


def _is_excluded_source(root: Path, path: Path) -> bool:
    rel = path.relative_to(root).as_posix()
    return rel.startswith(EXCLUDED_PATH_PREFIXES)


def _is_scannable_source(path: Path) -> bool:
    if '__pycache__' in path.parts:
        return False
    return path.suffix.lower() in ALLOWED_SUFFIXES


# ============================================================================
# Module State
# ============================================================================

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
