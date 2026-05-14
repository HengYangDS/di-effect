"""Audit local task-branch closeout backlog.

Responsibility: expose task-closeout audit as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, report rendering, and delegation to closeout-audit helpers only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    EXPECTED_PRIMARY_BRANCH_OPTION,
)
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_closeout.audit import audit_task_closeout

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_OUTPUT_JSON_PATH = 'var/artifacts/coordination/task_closeout_audit.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Audit local task/* worktrees and refs by closeout state.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    output_json_path: str = typer.Option(
        _DEFAULT_OUTPUT_JSON_PATH,
        '--output-json-path',
        help='JSON audit report path.',
    ),
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    strict: bool = typer.Option(
        False,
        '--strict/--no-strict',
        help='Return non-zero when review-required task-closeout entries remain.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the local task-closeout audit."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    result = audit_task_closeout(
        current_root,
        current_root=current_root,
        expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
        or None,
    )
    payload = {
        'current_root': str(result.primary_status.current_root),
        'primary_root': str(result.primary_status.primary_worktree.path),
        'primary_branch': result.primary_status.expected_branch,
        'summary': _summary(result.entries),
        'entries': [_serialize_entry(item) for item in result.entries],
    }
    summary = payload['summary']
    closeability = _closeability(summary)
    payload['closeability'] = closeability
    report = write_json_report(
        root=current_root,
        output_json=str(getattr(args, 'output_json_path', '') or _DEFAULT_OUTPUT_JSON_PATH),
        payload=payload,
        status='pass' if closeability != 'blocked' else 'blocked',
        exit_code=0 if closeability != 'blocked' else 1,
    )
    emit_line(
        'Task closeout audit: closeability={} ready_to_close={} ready_to_retire={} ready_to_archive_ref={} active_local_state={} preserved_local_state={} retained_worktree={} review={} other={} report={}'.format(
            closeability,
            int(summary['ready_to_close']),
            int(summary['ready_to_retire']),
            int(summary['ready_to_archive_ref']),
            int(summary['active_local_state']),
            int(summary['preserved_local_state']),
            int(summary['retained_worktree']),
            int(summary['review']),
            int(summary['other']),
            report.output_path,
        )
    )
    if bool(getattr(args, 'strict', False)) and closeability == 'blocked':
        return 1
    return 0


def _serialize_entry(item: TaskCloseoutAuditEntry) -> dict:
    return {
        'branch_name': item.branch_name,
        'branch_head': item.branch_head,
        'has_active_worktree': bool(item.has_active_worktree),
        'worktree_path': str(item.worktree_path) if item.worktree_path is not None else None,
        'worktree_dirty': item.worktree_dirty,
        'worktree_locked': bool(item.worktree_locked),
        'worktree_lock_reason': item.worktree_lock_reason,
        'landed_in_primary': bool(item.landed_in_primary),
        'classification': item.classification,
        'branch_to_primary_unique_count': int(item.branch_to_primary_unique_count),
        'primary_to_branch_unique_count': int(item.primary_to_branch_unique_count),
        'reason_codes': list(item.reason_codes),
        'recommended_command': item.recommended_command,
    }


def _summary(entries: Tuple[TaskCloseoutAuditEntry, ...]) -> Dict[str, int]:
    counts = {
        'ready_to_close': 0,
        'ready_to_retire': 0,
        'ready_to_archive_ref': 0,
        'active_local_state': 0,
        'preserved_local_state': 0,
        'retained_worktree': 0,
        'review': 0,
        'other': 0,
    }
    for item in entries:
        key = str(item.classification or 'other')
        if key not in counts:
            key = 'other'
        counts[key] += 1
    return counts


def _closeability(summary: Dict[str, int]) -> str:
    blocking = int(summary['review']) + int(summary['other'])
    if blocking > 0:
        return 'blocked'
    actionable = (
        int(summary['ready_to_close'])
        + int(summary['ready_to_retire'])
        + int(summary['ready_to_archive_ref'])
        + int(summary['active_local_state'])
        + int(summary['preserved_local_state'])
    )
    if actionable > 0:
        return 'ready_with_actions'
    return 'clear'
