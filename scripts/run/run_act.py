"""Run GitHub Actions workflows locally with act."""

# ============================================================================
# Imports
# ============================================================================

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
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    event='push',
    workflow='.config/ci/act.local.yml',
    job='',
    dry_run=False,
    verbose=False,
    actor='',
    pull=False,
    platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
    extra_args=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run GitHub Actions locally with act.', add_completion=False)
EXTRA_ARGS_OPTION = typer.Option(
    _DEFAULTS.extra_args,
    '--extra-arg',
    help='Additional act args (repeatable).',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    event: str = typer.Option(
        _DEFAULTS.event,
        '--event',
        help='GitHub event name passed to act (for example: push, pull_request, workflow_dispatch).',
    ),
    workflow: str = typer.Option(
        _DEFAULTS.workflow,
        '--workflow',
        help='Workflow file path passed to act -W.',
    ),
    job: str = typer.Option(
        _DEFAULTS.job,
        '--job',
        help='Optional job id passed to act -j.',
    ),
    dry_run: bool = typer.Option(
        _DEFAULTS.dry_run,
        '--dry-run',
        help='Run act in dry-run mode (-n).',
    ),
    verbose: bool = typer.Option(
        _DEFAULTS.verbose,
        '--verbose',
        help='Enable verbose logs (-v).',
    ),
    actor: str = typer.Option(
        _DEFAULTS.actor,
        '--actor',
        help='Override actor name (--actor).',
    ),
    pull: bool = typer.Option(
        _DEFAULTS.pull,
        '--pull',
        help='Always pull images before running jobs.',
    ),
    platform_image: str = typer.Option(
        _DEFAULTS.platform_image,
        '--platform-image',
        help='Default image mapping passed to act -P (set empty to disable).',
    ),
    extra_args: Optional[List[str]] = EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run act with repository defaults."""
    args = SimpleNamespace(
        event=event,
        workflow=workflow,
        job=job,
        dry_run=dry_run,
        verbose=verbose,
        actor=actor,
        pull=pull,
        platform_image=platform_image,
        extra_args=extra_args,
    )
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


def _run(args: SimpleNamespace) -> int:
    """Execute act command."""
    executable = find_executable('act')
    if not executable:
        emit_line('act is not available. Install from https://github.com/nektos/act.')
        emit_line('Container mode suggestion: run inside tools/autonomy runtime image.')
        return 127

    root = repo_root()
    command = _build_command(executable=executable, root=root, args=args)
    result = run_command(command, cwd=root, check=False)
    return int(result.returncode)


def _build_command(*, executable: str, root: Path, args: SimpleNamespace) -> List[str]:
    """Build act command argv."""
    command = [executable, str(args.event).strip() or 'push']
    workflow = Path(str(args.workflow).strip() or _DEFAULTS.workflow)
    if not workflow.is_absolute():
        workflow = (root / workflow).resolve()
    command.extend(['-W', str(workflow)])
    job = str(args.job).strip()
    if job:
        command.extend(['-j', job])
    actor = str(args.actor).strip()
    if actor:
        command.extend(['--actor', actor])
    if bool(args.pull):
        command.append('--pull')
    platform_image = str(args.platform_image).strip()
    if platform_image:
        command.extend(['-P', platform_image])
    if bool(args.dry_run):
        command.append('-n')
    if bool(args.verbose):
        command.append('-v')
    for item in list(args.extra_args or []):
        token = str(item).strip()
        if token:
            command.append(token)
    return command


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
