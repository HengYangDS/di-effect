"""Run GitLab CI jobs locally via gitlab-ci-local."""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.gitlab_ci_validation_runtime import run_gitlab_validation
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'
_FORCE_SHELL_EXECUTOR_ARG = '--force-shell-executor'
_FORCE_SHELL_EXECUTOR_NEGATION_ARG = '--no-force-shell-executor'
_TRANSIENT_BUILDS_REL = Path('.gitlab-ci-local') / 'builds'
_DEFAULTS = SimpleNamespace(
    pipeline_file='.config/ci/gitlab-ci.local.yml',
    job='',
    list_jobs=False,
    dry_run=False,
    extra_args=None,
    validate_backend='none',
    validate_dry_run=False,
    validate_include_jobs=False,
    validate_ref='',
    validate_extra_args=None,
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
VALIDATE_EXTRA_ARGS_OPTION = typer.Option(
    _DEFAULTS.validate_extra_args,
    '--validate-extra-arg',
    help='Additional arg for GitLab CI validator backend (repeatable).',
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
    validate_backend: str = typer.Option(
        _DEFAULTS.validate_backend,
        '--validate-backend',
        help='Optional preflight validator: none|auto|glab|gitlab-ci-local.',
    ),
    validate_dry_run: bool = typer.Option(
        _DEFAULTS.validate_dry_run,
        '--validate-dry-run',
        help='Use official dry-run simulation when validator backend supports it.',
    ),
    validate_include_jobs: bool = typer.Option(
        _DEFAULTS.validate_include_jobs,
        '--validate-include-jobs',
        help='Include resolved jobs in validator output when backend supports it.',
    ),
    validate_ref: str = typer.Option(
        _DEFAULTS.validate_ref,
        '--validate-ref',
        help='Git ref for official validator backend.',
    ),
    validate_extra_args: Optional[List[str]] = VALIDATE_EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run gitlab-ci-local using repository defaults."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        pipeline_file=pipeline_file,
        job=job,
        list_jobs=list_jobs,
        dry_run=dry_run,
        extra_args=extra_args,
        validate_backend=validate_backend,
        validate_dry_run=validate_dry_run,
        validate_include_jobs=validate_include_jobs,
        validate_ref=validate_ref,
        validate_extra_args=validate_extra_args,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute gitlab-ci-local command."""
    root = repo_root()
    _cleanup_transient_builds(root)
    try:
        validate_backend = str(getattr(args, 'validate_backend', 'none') or 'none')
        if validate_backend != 'none':
            try:
                validate_code = run_gitlab_validation(
                    root=root,
                    validator=validate_backend,
                    pipeline_file=str(args.pipeline_file),
                    dry_run=bool(getattr(args, 'validate_dry_run', False)),
                    include_jobs=bool(getattr(args, 'validate_include_jobs', False)),
                    ref=str(getattr(args, 'validate_ref', '') or ''),
                    extra_args=list(getattr(args, 'validate_extra_args', []) or []),
                )
            except ValueError as exc:
                raise typer.BadParameter(str(exc)) from exc
            if validate_code != 0:
                return validate_code
        command = _build_command(root=root, args=args)
        result = run_command(command, cwd=root, check=False)
        return int(result.returncode)
    finally:
        # Keep local gitlab-ci-local build residue out of repo layout/policy scans.
        _cleanup_transient_builds(root)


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
    if _should_force_shell_executor(args.extra_args):
        command.append(_FORCE_SHELL_EXECUTOR_ARG)
    for item in list(args.extra_args or []):
        token = str(item).strip()
        if token:
            command.append(token)
    return command


def _cleanup_transient_builds(root: Path) -> None:
    """Remove gitlab-ci-local transient build state from the repository."""
    shutil.rmtree(root / _TRANSIENT_BUILDS_REL, ignore_errors=True)


def _should_force_shell_executor(extra_args: Optional[Sequence[object]]) -> bool:
    """Return whether docker-gate execution should force gitlab-ci-local shell mode."""
    if not _in_docker_gate():
        return False
    tokens = {str(item or '').strip() for item in list(extra_args or []) if str(item or '').strip()}
    return (
        _FORCE_SHELL_EXECUTOR_ARG not in tokens and _FORCE_SHELL_EXECUTOR_NEGATION_ARG not in tokens
    )


def _in_docker_gate() -> bool:
    """Return whether the current process runs inside the repo Docker gate."""
    token = str(os.environ.get(_DOCKER_GATE_MARKER_ENV, '') or '').strip().lower()
    return token not in {'', '0', 'false', 'no', 'off'}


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
