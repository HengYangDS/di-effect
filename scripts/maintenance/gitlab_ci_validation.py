"""Shared GitLab CI validation helpers for official and local backends."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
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
from scripts.maintenance import external_quality_tools  # noqa: E402

LOCAL_GITLAB_VALIDATOR = 'gitlab-ci-local'
VALID_GITLAB_VALIDATORS = frozenset({'auto', 'glab', LOCAL_GITLAB_VALIDATOR, 'none'})
DEFAULT_GITLAB_PIPELINE_FILES = external_quality_tools.DEFAULT_GITLAB_PIPELINE_FILES

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate GitLab CI definitions with glab ci lint.', add_completion=False)
PIPELINE_FILE_OPTION = typer.Option(
    None,
    '--pipeline-file',
    help='Pipeline file to validate (repeatable). Defaults to discovered GitLab CI targets.',
)
EXTRA_ARGS_OPTION = typer.Option(
    None,
    '--extra-arg',
    help='Additional glab ci lint arg (repeatable).',
)


@app.command()
def run(
    ctx: typer.Context,
    pipeline_file: Optional[List[str]] = PIPELINE_FILE_OPTION,
    validator: str = typer.Option(
        'auto',
        '--validator',
        help='Validator backend: auto|glab|gitlab-ci-local|none.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Use official dry-run simulation output.',
    ),
    include_jobs: bool = typer.Option(
        False,
        '--include-jobs',
        help='Include resolved jobs in validator output.',
    ),
    ref: str = typer.Option(
        '',
        '--ref',
        help='Git ref for glab ci lint.',
    ),
    extra_args: Optional[List[str]] = EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate one or more GitLab CI pipeline files."""
    args = SimpleNamespace(
        pipeline_file=pipeline_file,
        validator=validator,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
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
    return _run_cli(args)


# ============================================================================
# Helpers
# ============================================================================


def _list_gitlab_ci_targets(root: Path) -> List[Path]:
    """List repo-relative GitLab CI pipeline targets that exist."""
    return external_quality_tools._list_gitlab_ci_targets(root)


def _gitlab_validator_available(name: str) -> bool:
    """Return True when a validator backend executable is available."""
    normalized = str(name or '').strip().lower()
    if normalized == LOCAL_GITLAB_VALIDATOR:
        return _gitlab_ci_local_available()
    return external_quality_tools._gitlab_validator_available(name, resolver=find_executable)


def _available_gitlab_validators() -> Tuple[str, ...]:
    """Return available GitLab validation backends in preference order."""
    available = []
    if _gitlab_validator_available('glab'):
        available.append('glab')
    if _gitlab_validator_available(LOCAL_GITLAB_VALIDATOR):
        available.append(LOCAL_GITLAB_VALIDATOR)
    return tuple(available)


def _gitlab_ci_local_available() -> bool:
    """Return True when gitlab-ci-local can be launched."""
    if find_executable(LOCAL_GITLAB_VALIDATOR) or find_executable('glci'):
        return True
    return (
        resolve_npx_command(
            LOCAL_GITLAB_VALIDATOR,
            install_hint='Install with `npm i -g gitlab-ci-local`.',
            required=False,
        )
        is not None
    )


def _resolve_gitlab_ci_local_command() -> List[str]:
    """Resolve gitlab-ci-local launcher command."""
    primary = find_executable(LOCAL_GITLAB_VALIDATOR)
    if primary:
        return [primary]
    alias = find_executable('glci')
    if alias:
        return [alias]
    resolved = resolve_npx_command(
        LOCAL_GITLAB_VALIDATOR,
        install_hint='Install with `npm i -g gitlab-ci-local`.',
        required=False,
    )
    if resolved is None:
        raise SystemExit(127)
    return list(resolved)


def _glab_auth_usable(root: Optional[Path] = None) -> bool:
    """Return True when glab authentication is usable for API-backed linting."""
    executable = find_executable('glab')
    if not executable:
        return False
    result = run_command(
        [executable, 'auth', 'status'],
        cwd=root if root is not None else repo_root(),
        check=False,
        capture_output=True,
    )
    return int(result.returncode) == 0


def _resolve_gitlab_validator_backend(
    requested: str,
    *,
    root: Optional[Path] = None,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
) -> str:
    """Resolve requested backend to a concrete validator."""
    normalized = str(requested or '').strip().lower() or 'auto'
    if normalized not in VALID_GITLAB_VALIDATORS:
        raise ValueError('validator must be one of: auto, glab, gitlab-ci-local, none')
    if normalized == 'none':
        return 'none'
    _ = (dry_run, include_jobs, ref)
    if normalized == 'auto':
        if _gitlab_validator_available('glab') and _glab_auth_usable(root):
            return 'glab'
        if _gitlab_validator_available(LOCAL_GITLAB_VALIDATOR):
            return LOCAL_GITLAB_VALIDATOR
        raise SystemExit(127)
    if normalized == 'glab':
        if not _gitlab_validator_available('glab'):
            raise SystemExit(127)
        return 'glab'
    if not _gitlab_validator_available(LOCAL_GITLAB_VALIDATOR):
        raise SystemExit(127)
    return LOCAL_GITLAB_VALIDATOR


def _build_gitlab_validation_command(
    *,
    root: Path,
    validator: str,
    pipeline_file: str,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    extra_args: Optional[Sequence[str]] = None,
) -> List[str]:
    """Build a GitLab CI validation command for the selected backend."""
    _ = root
    backend = _resolve_gitlab_validator_backend(
        validator,
        root=root,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
    )
    pipeline = str(Path(str(pipeline_file).strip() or DEFAULT_GITLAB_PIPELINE_FILES[0].as_posix()))
    args = []
    for item in list(extra_args or []):
        token = str(item).strip()
        if token:
            args.append(token)
    if backend == 'glab':
        executable = find_executable('glab')
        if not executable:
            raise SystemExit(127)
        command = [executable, 'ci', 'lint', pipeline]
        if dry_run:
            command.append('--dry-run')
        if include_jobs:
            command.append('--include-jobs')
        ref_token = str(ref or '').strip()
        if ref_token:
            command.extend(['--ref', ref_token])
        command.extend(args)
        return command
    command = [*_resolve_gitlab_ci_local_command(), '--file', pipeline, '--list']
    command.extend(args)
    return command


def _run_gitlab_validation(
    *,
    root: Path,
    validator: str,
    pipeline_file: str,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    extra_args: Optional[Sequence[str]] = None,
) -> int:
    """Execute GitLab CI validation via the selected backend."""
    command = _build_gitlab_validation_command(
        root=root,
        validator=validator,
        pipeline_file=pipeline_file,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
        extra_args=extra_args,
    )
    result = run_command(command, cwd=root, check=False)
    return int(result.returncode)


def _resolve_pipeline_targets(root: Path, raw_pipeline_files: Optional[Sequence[str]]) -> List[str]:
    """Resolve pipeline-file inputs or fall back to discovered GitLab CI targets."""
    targets: List[str] = []
    if raw_pipeline_files:
        for item in list(raw_pipeline_files):
            token = str(item or '').strip()
            if token:
                targets.append(Path(token).as_posix())
        return targets
    return [path.as_posix() for path in _list_gitlab_ci_targets(root)]


def _run_cli(args: SimpleNamespace) -> int:
    """Execute validation across resolved GitLab CI targets."""
    root = repo_root()
    validator = str(getattr(args, 'validator', 'auto') or 'auto').strip().lower() or 'auto'
    if validator == 'none':
        emit_line('GitLab CI validation skipped (validator=none).')
        return 0
    targets = _resolve_pipeline_targets(root, getattr(args, 'pipeline_file', None))
    if not targets:
        emit_line('GitLab CI validation skipped (no pipeline targets).')
        return 0
    try:
        for pipeline_file in targets:
            exit_code = _run_gitlab_validation(
                root=root,
                validator=validator,
                pipeline_file=pipeline_file,
                dry_run=bool(getattr(args, 'dry_run', False)),
                include_jobs=bool(getattr(args, 'include_jobs', False)),
                ref=str(getattr(args, 'ref', '') or ''),
                extra_args=list(getattr(args, 'extra_args', []) or []),
            )
            if exit_code != 0:
                return exit_code
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    except SystemExit as exc:
        return int(exc.code or 1)
    emit_line('GitLab CI validation passed for {0} target(s).'.format(len(targets)))
    return 0


def __getattr__(name: str):
    """Provide compatibility access for legacy GitLab CI helper names."""
    legacy_members = (
        ('list_gitlab_ci_targets', _list_gitlab_ci_targets),
        ('gitlab_validator_available', _gitlab_validator_available),
        ('available_gitlab_validators', _available_gitlab_validators),
        ('resolve_gitlab_validator_backend', _resolve_gitlab_validator_backend),
        ('build_gitlab_validation_command', _build_gitlab_validation_command),
        ('run_gitlab_validation', _run_gitlab_validation),
    )
    for key, value in legacy_members:
        if name == key:
            return value
    raise AttributeError(name)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
