"""Audit forbidden published remote-tracking branches.

Responsibility: expose forbidden-remote-branch audit as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, report rendering, and delegation to remote-audit helpers only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.branch_promotion.remote_audit import ForbiddenRemoteBranchAuditEntry
from di_effect_tooling.repo.branch_promotion.remote_audit import audit_forbidden_remote_branches
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report

# ============================================================================
# Definition Support
# ============================================================================

_DEFAULT_OUTPUT_JSON_PATH = 'var/artifacts/coordination/forbidden_remote_branch_audit.json'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.branch.audit-forbidden-remote')
_EXPLICIT_OPTIONS = {
    'output_json_path': ('--output-json-path',),
    'remote_name': ('--remote-name',),
    'strict': ('--strict', '--no-strict'),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Audit local remote-tracking refs for published task/* and integration/* residue.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    output_json_path: Annotated[
        str,
        cyclopts.Parameter(
            name='--output-json-path',
            help='JSON audit report path.',
        ),
    ] = _DEFAULT_OUTPUT_JSON_PATH,
    remote_name: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--remote-name',
            help='Optional remote-name filter (default: all locally tracked remotes).',
            show_default=False,
        ),
    ] = None,
    strict: Annotated[
        bool,
        cyclopts.Parameter(
            name='--strict',
            help='Return non-zero when forbidden published remote branches remain.',
        ),
    ] = False,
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
    """Run the forbidden remote-branch audit."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    result = audit_forbidden_remote_branches(
        current_root,
        remote_name=str(getattr(args, 'remote_name', '') or '').strip() or None,
    )
    payload = {
        'current_root': str(current_root.resolve()),
        'remote_name': result.remote_name,
        'scanned_remote_names': list(result.scanned_remote_names),
        'scanned_remote_ref_count': int(result.scanned_remote_ref_count),
        'summary': _summary(result.entries),
        'entries': [_serialize_entry(item) for item in result.entries],
    }
    summary = payload['summary']
    report = write_json_report(
        root=current_root,
        output_json=str(getattr(args, 'output_json_path', '') or _DEFAULT_OUTPUT_JSON_PATH),
        payload=payload,
        status='pass' if int(summary['total']) == 0 else 'blocked',
        exit_code=0 if int(summary['total']) == 0 else 1,
    )
    scope = result.remote_name or 'all-remotes'
    emit_line(
        'Forbidden remote branch audit: scope={} task={} integration={} total={} report={}'.format(
            scope,
            int(summary['task']),
            int(summary['integration']),
            int(summary['total']),
            report.output_path,
        )
    )
    if bool(getattr(args, 'strict', False)) and int(summary['total']) > 0:
        return 1
    return 0


def _serialize_entry(item: ForbiddenRemoteBranchAuditEntry) -> dict:
    return {
        'remote_name': item.remote_name,
        'remote_ref': item.remote_ref,
        'branch_name': item.branch_name,
        'branch_head': item.branch_head,
        'branch_role': item.branch_role,
        'issues': list(item.issues),
        'recommended_delete_command': item.recommended_delete_command,
    }


def _summary(entries: tuple[ForbiddenRemoteBranchAuditEntry, ...]) -> dict[str, int]:
    counts = {
        'task': 0,
        'integration': 0,
        'total': 0,
    }
    for item in entries:
        counts['total'] += 1
        role = str(item.branch_role or '').strip()
        if role in counts:
            counts[role] += 1
    return counts


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
