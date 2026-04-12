#!/usr/bin/env python
"""Audit local task-branch closeout backlog.

Responsibility: Classify local `task/*` worktrees and refs by closeout state and emit one
machine-readable report for the current repository.
Usage: Run via ``python -m scripts.git.audit_task_closeout`` from the primary or any linked
checkout.
Boundary: Reads local git state only; does not mutate branches, worktrees, or remotes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.task_closeout import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_closeout import audit_task_closeout

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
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
    expected_primary_branch: Optional[str] = typer.Option(
        None,
        '--expected-primary-branch',
        help='Override the expected primary integration branch (default: dev).',
    ),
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
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        output_json_path=output_json_path,
        expected_primary_branch=expected_primary_branch,
        strict=strict,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one task-closeout audit cycle."""
    result = audit_task_closeout(
        current_root,
        current_root=current_root,
        expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
        or None,
    )
    output_path = resolve_repo_path(current_root, str(getattr(args, 'output_json_path', '')))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'current_root': str(result.primary_status.current_root),
        'primary_root': str(result.primary_status.primary_worktree.path),
        'primary_branch': result.primary_status.expected_branch,
        'summary': _summary(result.entries),
        'entries': [_serialize_entry(item) for item in result.entries],
    }
    write_json_document(
        output_path,
        payload,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )
    summary = payload['summary']
    emit_line(
        'Task closeout audit: ready_to_close={0} ready_to_retire={1} ready_to_archive_ref={2} review={3} report={4}'.format(
            int(summary['ready_to_close']),
            int(summary['ready_to_retire']),
            int(summary['ready_to_archive_ref']),
            int(summary['review']),
            output_path,
        )
    )
    if bool(getattr(args, 'strict', False)) and int(summary['review']) > 0:
        return 1
    return 0


def _serialize_entry(item: TaskCloseoutAuditEntry) -> dict:
    """Serialize one audit entry into JSON-safe primitives."""
    return {
        'branch_name': item.branch_name,
        'branch_head': item.branch_head,
        'has_active_worktree': bool(item.has_active_worktree),
        'worktree_path': str(item.worktree_path) if item.worktree_path is not None else None,
        'worktree_dirty': item.worktree_dirty,
        'landed_in_primary': bool(item.landed_in_primary),
        'classification': item.classification,
        'branch_to_primary_unique_count': int(item.branch_to_primary_unique_count),
        'primary_to_branch_unique_count': int(item.primary_to_branch_unique_count),
        'reason_codes': list(item.reason_codes),
        'recommended_command': item.recommended_command,
    }


def _summary(entries: Tuple[TaskCloseoutAuditEntry, ...]) -> Dict[str, int]:
    """Return aggregate counts for audit entries."""
    counts = {
        'ready_to_close': 0,
        'ready_to_retire': 0,
        'ready_to_archive_ref': 0,
        'review': 0,
    }
    for item in entries:
        key = str(item.classification or 'review')
        if key not in counts:
            key = 'review'
        counts[key] += 1
    return counts


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
