"""Archive one OpenSpec change via the official CLI and repo-local closeout cleanup."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_archive_layout import OPENSPEC_ARCHIVE_ROOT
from di_effect_tooling.repo.openspec_archive_layout import apply_archive_cleanup
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Archive one OpenSpec change using official CLI semantics plus repo-local closeout.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    change: str = typer.Argument(..., metavar='CHANGE', help='Active change slug to archive.'),
    yes: bool = typer.Option(False, '--yes', help='Pass --yes through to `openspec archive`.'),
    skip_specs: bool = typer.Option(
        False,
        '--skip-specs',
        help='Pass --skip-specs through to `openspec archive` when live specs are already synced.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the archive closeout command."""
    args = SimpleNamespace(change=change, yes=yes, skip_specs=skip_specs)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_openspec_command() -> List[str]:
    """Resolve the official OpenSpec CLI command for the current platform."""
    for candidate in ('openspec.cmd', 'openspec.exe', 'openspec'):
        resolved = shutil.which(candidate)
        if resolved:
            return [resolved]
    resolved_ps1 = shutil.which('openspec.ps1')
    if resolved_ps1:
        powershell = (
            shutil.which('pwsh')
            or shutil.which('powershell')
            or shutil.which('powershell.exe')
            or 'powershell.exe'
        )
        return [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', resolved_ps1]
    return ['openspec']


def _run(args: SimpleNamespace) -> int:
    """Archive one change and then normalize archive-local residue."""
    change = str(getattr(args, 'change', '') or '').strip()
    if not change:
        emit_line('Change name is required.')
        return 1

    root = repo_root()
    command = [*_resolve_openspec_command(), 'archive', change]
    if bool(getattr(args, 'yes', False)):
        command.append('--yes')
    if bool(getattr(args, 'skip_specs', False)):
        command.append('--skip-specs')

    emit_line('Running official archive command: {0}'.format(' '.join(command)))
    try:
        result = run_command(command, cwd=root, capture_output=True, check=False)
    except OSError as exc:
        emit_line('Failed to run official archive command: {0}'.format(exc))
        return 1

    stdout = str(result.stdout or '').strip()
    stderr = str(result.stderr or '').strip()
    if stdout:
        emit_line(stdout)
    if stderr:
        emit_line(stderr)

    if int(result.returncode) != 0:
        emit_line('OpenSpec archive failed before repo-local cleanup.')
        return int(result.returncode)

    actions = apply_archive_cleanup(root / OPENSPEC_ARCHIVE_ROOT)
    if actions:
        emit_line('Applied repo-local archive cleanup actions:')
        for action in actions:
            emit_line('- {0}'.format(action))
    else:
        emit_line('Archive layout already canonical after official archive.')

    emit_line('Archive closeout completed for {0}.'.format(change))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
