"""DocOS rollout batch execution."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_content_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_quality_check_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath

# ============================================================================
# Types and Constants
# ============================================================================

CommandRunner = Callable[..., object]
BatchHandler = Callable[['RolloutBatchContext'], int]

# ============================================================================
# Public API
# ============================================================================


@frozen
class RolloutBatchContext:
    """Execution context shared by DocOS rollout batch handlers."""

    root: Path
    report_root: Path
    mode: str
    with_cleanup: bool
    contracts_warn_only: bool
    uniqueness_warn_only: bool
    uniqueness_threshold: float
    quality_root: str
    contracts_strict_paths: List[str]
    command_runner: CommandRunner
    emit: Callable[..., None]


def build_batch_handlers() -> Dict[str, BatchHandler]:
    """Return canonical rollout batch handlers."""
    return {
        'baseline': _run_baseline,
        'plan': _run_plan,
        'control-plane': _run_control_plane,
        'scaffold': _run_scaffold,
        'quality': _run_quality,
        'rebalance': _run_rebalance,
        'cleanup': _run_cleanup,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _run_plan(context: RolloutBatchContext) -> int:
    note_path = context.root / 'changes' / '2026-03-03-docos-rollout.md'
    if context.mode == 'check' or note_path.exists():
        return 0
    write_text_path(
        note_path,
        '# DocOS Rollout\n\n- **Status**: Planned\n\n## Batches\n\nTBD.\n',
        encoding='utf-8',
    )
    return 0


def _run_control_plane(context: RolloutBatchContext) -> int:
    command = build_required_command_plane_tool_command(
        'docs.sync.registry',
        '--source',
        'filesystem',
        '--prune',
    )
    if context.mode == 'check':
        command.append('--check')
    return _run_repo_command(context, command)


def _run_baseline(context: RolloutBatchContext) -> int:
    command = build_docs_quality_check_command('doc-metrics', '--json')
    exit_code = _run_repo_command(context, command)
    metrics_path = context.root / 'var' / 'artifacts' / 'docs' / 'metrics.json'
    if metrics_path.is_file():
        target = context.report_root / 'baseline-metrics.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(metrics_path, target)
    return exit_code


def _run_scaffold(context: RolloutBatchContext) -> int:
    command = build_required_command_plane_tool_command('docs.artifacts.control')
    if context.mode == 'check':
        command.append('--check')
    return _run_repo_command(context, command)


def _run_quality(context: RolloutBatchContext) -> int:
    commands: List[List[str]] = []
    if context.contracts_warn_only and context.contracts_strict_paths:
        commands.append(
            _contracts_command(
                context,
                warn_only=False,
                extra_paths=context.contracts_strict_paths,
            )
        )
    commands.append(_contracts_command(context, warn_only=context.contracts_warn_only))
    commands.append(_uniqueness_command(context))
    for command_name in (
        'path-guidance',
        'guidelines-links',
        'redirect-mapping-duplication',
        'registry-completeness',
        'registry-orphans',
        'registry-validation',
        'machine-doc-schema',
    ):
        commands.append(build_docs_governance_check_command(command_name))
    for command in commands:
        exit_code = _run_repo_command(context, command)
        if exit_code != 0:
            return exit_code
    return 0


def _run_rebalance(context: RolloutBatchContext) -> int:
    command = build_required_command_plane_tool_command('docs.rebalance')
    if context.mode == 'check':
        command.append('--check')
    return _run_repo_command(context, command)


def _run_cleanup(context: RolloutBatchContext) -> int:
    if not context.with_cleanup:
        return 0
    command = build_docs_content_check_command('markdown-line-breaks')
    return _run_repo_command(context, command)


def _contracts_command(
    context: RolloutBatchContext,
    *,
    warn_only: bool,
    extra_paths: Optional[List[str]] = None,
) -> List[str]:
    command = build_docs_governance_check_command('contracts', '--root', context.quality_root)
    if warn_only:
        command.append('--warn-only')
    command.extend(extra_paths or [])
    return command


def _uniqueness_command(context: RolloutBatchContext) -> List[str]:
    command = build_docs_quality_check_command(
        'doc-uniqueness',
        '--root',
        context.quality_root,
        '--threshold',
        str(context.uniqueness_threshold),
    )
    if context.uniqueness_warn_only:
        command.append('--warn-only')
    return command


def _run_repo_command(context: RolloutBatchContext, command: List[str]) -> int:
    result = context.command_runner(
        command, cwd=context.root, env=apply_pythonpath(root=context.root)
    )
    return command_exit_code(result)
