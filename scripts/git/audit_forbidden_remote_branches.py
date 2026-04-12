#!/usr/bin/env python
"""Audit forbidden published remote-tracking branches.

Responsibility: Classify locally tracked remote refs that publish local-only branch roles and emit
one machine-readable report for the current repository.
Usage: Run via ``python -m scripts.git.audit_forbidden_remote_branches`` from the primary or any
linked checkout.
Boundary: Reads local remote-tracking refs only; does not fetch, prune, or delete remotes.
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
from di_effect_tooling.repo.branch_promotion.remote_audit import ForbiddenRemoteBranchAuditEntry
from di_effect_tooling.repo.branch_promotion.remote_audit import audit_forbidden_remote_branches
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULT_OUTPUT_JSON_PATH = 'var/artifacts/coordination/forbidden_remote_branch_audit.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Audit local remote-tracking refs for published task/* and integration/* residue.',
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
    remote_name: Optional[str] = typer.Option(
        None,
        '--remote-name',
        help='Optional remote-name filter (default: all locally tracked remotes).',
    ),
    strict: bool = typer.Option(
        False,
        '--strict/--no-strict',
        help='Return non-zero when forbidden published remote branches remain.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the forbidden remote-branch audit."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        output_json_path=output_json_path,
        remote_name=remote_name,
        strict=strict,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one forbidden remote-branch audit cycle."""
    result = audit_forbidden_remote_branches(
        current_root,
        remote_name=str(getattr(args, 'remote_name', '') or '').strip() or None,
    )
    output_path = resolve_repo_path(current_root, str(getattr(args, 'output_json_path', '')))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'current_root': str(current_root.resolve()),
        'remote_name': result.remote_name,
        'scanned_remote_names': list(result.scanned_remote_names),
        'scanned_remote_ref_count': int(result.scanned_remote_ref_count),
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
    scope = result.remote_name or 'all-remotes'
    emit_line(
        'Forbidden remote branch audit: scope={0} task={1} integration={2} total={3} report={4}'.format(
            scope,
            int(summary['task']),
            int(summary['integration']),
            int(summary['total']),
            output_path,
        )
    )
    if bool(getattr(args, 'strict', False)) and int(summary['total']) > 0:
        return 1
    return 0


def _serialize_entry(item: ForbiddenRemoteBranchAuditEntry) -> dict:
    """Serialize one audit entry into JSON-safe primitives."""
    return {
        'remote_name': item.remote_name,
        'remote_ref': item.remote_ref,
        'branch_name': item.branch_name,
        'branch_head': item.branch_head,
        'branch_role': item.branch_role,
        'issues': list(item.issues),
        'recommended_delete_command': item.recommended_delete_command,
    }


def _summary(entries: Tuple[ForbiddenRemoteBranchAuditEntry, ...]) -> Dict[str, int]:
    """Return aggregate counts for forbidden published remote branches."""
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


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
