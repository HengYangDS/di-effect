"""Run GitLab CI jobs locally via gitlab-ci-local."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    pipeline_file='.config/ci/gitlab-ci.local.yml',
    job='',
    list_jobs=False,
    dry_run=False,
    extra_args=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run GitLab CI locally with gitlab-ci-local.', add_completion=False)
EXTRA_ARGS_OPTION = typer.Option(
    _DEFAULTS.extra_args,
    '--extra-arg',
    help='Additional gitlab-ci-local args (repeatable).',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    pipeline_file: str = typer.Option(
        _DEFAULTS.pipeline_file,
        '--pipeline-file',
        help='Path to .gitlab-ci.yml file.',
    ),
    job: str = typer.Option(
        _DEFAULTS.job,
        '--job',
        help='Optional job name to run.',
    ),
    list_jobs: bool = typer.Option(
        _DEFAULTS.list_jobs,
        '--list-jobs',
        help='List jobs and exit.',
    ),
    dry_run: bool = typer.Option(
        _DEFAULTS.dry_run,
        '--dry-run',
        help='Run in dry-run mode.',
    ),
    extra_args: Optional[List[str]] = EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run gitlab-ci-local using repository defaults."""
    args = SimpleNamespace(
        pipeline_file=pipeline_file,
        job=job,
        list_jobs=list_jobs,
        dry_run=dry_run,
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
    """Execute gitlab-ci-local command."""
    root = repo_root()
    command = _build_command(root=root, args=args)
    result = run_command(command, cwd=root, check=False)
    return int(result.returncode)


def _build_command(*, root: Path, args: SimpleNamespace) -> List[str]:
    """Build gitlab-ci-local command argv."""
    _ = root
    executable = list(_resolve_executable())
    pipeline_file = Path(str(args.pipeline_file).strip() or _DEFAULTS.pipeline_file)
    pipeline_path = str(pipeline_file)

    command = [*executable, '--file', pipeline_path]
    if bool(args.list_jobs):
        command.append('--list')
    if bool(args.dry_run):
        command.append('--dry-run')
    job = str(args.job).strip()
    if job:
        command.append(job)
    for item in list(args.extra_args or []):
        token = str(item).strip()
        if token:
            command.append(token)
    return command


def _resolve_executable() -> Sequence[str]:
    """Resolve gitlab-ci-local executable."""
    primary = find_executable('gitlab-ci-local')
    if primary:
        return [primary]
    alias = find_executable('glci')
    if alias:
        return [alias]
    try:
        return list(
            resolve_npx_command(
                'gitlab-ci-local',
                install_hint='Install with `npm i -g gitlab-ci-local`.',
            )
        )
    except SystemExit:
        raise SystemExit(127) from None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
