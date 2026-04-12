"""Run pip-audit with repo defaults."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_REQUIREMENTS = SCRIPT_ROOT / '.config' / 'requirements' / 'requirements-dev.lock'
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'security' / 'pip-audit.json'
DEFAULT_CACHE_DIR = SCRIPT_ROOT / 'var' / 'cache' / 'pip-audit'
DEFAULT_TIMEOUT = 600

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run pip-audit with repo defaults.', add_completion=False)

_REQUIREMENTS_OPTION = typer.Option(
    None,
    '--requirements',
    '-r',
    help='Requirement file(s) to audit (defaults to requirements-dev.lock).',
)
_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    '-o',
    help='Output report path.',
)
_FORMAT_OPTION = typer.Option(
    'json',
    '--format',
    '-f',
    help='Output format.',
)
_NO_DEPS_OPTION = typer.Option(
    True,
    '--no-deps/--resolve-deps',
    help='Skip dependency resolution (recommended for lock files).',
)
_SERVICE_OPTION = typer.Option(
    None,
    '--service',
    '-s',
    help='Vulnerability service override.',
)
_TIMEOUT_OPTION = typer.Option(
    DEFAULT_TIMEOUT,
    '--timeout',
    help='Socket timeout in seconds.',
)
_CACHE_DIR_OPTION = typer.Option(
    DEFAULT_CACHE_DIR,
    '--cache-dir',
    help='HTTP cache directory override.',
)
_PROGRESS_SPINNER_OPTION = typer.Option(
    None,
    '--progress-spinner',
    help='Progress spinner mode (on/off).',
)
_CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Skip when no dependency changes are detected.',
)
_BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Base git ref for diff when using --changed-only.',
)
_HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Head git ref for diff when using --changed-only.',
)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    requirements: Optional[List[Path]] = _REQUIREMENTS_OPTION,
    output: Optional[Path] = _OUTPUT_OPTION,
    format: str = _FORMAT_OPTION,
    no_deps: bool = _NO_DEPS_OPTION,
    service: Optional[str] = _SERVICE_OPTION,
    timeout: Optional[int] = _TIMEOUT_OPTION,
    cache_dir: Optional[Path] = _CACHE_DIR_OPTION,
    progress_spinner: Optional[str] = _PROGRESS_SPINNER_OPTION,
    changed_only: bool = _CHANGED_ONLY_OPTION,
    base: Optional[str] = _BASE_OPTION,
    head: Optional[str] = _HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run pip-audit with repo defaults."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        requirements=requirements,
        output=output,
        format=format,
        no_deps=no_deps,
        service=service,
        timeout=timeout,
        cache_dir=cache_dir,
        progress_spinner=progress_spinner,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
    if args.changed_only and _should_skip_changed_only(args):
        emit_line('No dependency changes detected; skipping pip-audit.')
        return 0

    req_paths = _resolve_requirements(args.requirements)
    if not _validate_requirement_paths(req_paths):
        return 1

    command = _resolve_command()
    if not command:
        return 1

    output_path = _resolve_output_path(args.output)
    cache_dir = _resolve_cache_dir(args.cache_dir)
    args_list = _build_args(command, req_paths, args, output_path, cache_dir)
    exit_code = run_labeled_command('Running pip-audit', args_list, cwd=SCRIPT_ROOT)
    if output_path:
        emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
    return exit_code


# ============================================================================
# Helpers
# ============================================================================


def _resolve_requirements(requirements: Optional[List[Path]]) -> List[Path]:
    """Resolve requirement paths to audit."""
    req_files = requirements or [DEFAULT_REQUIREMENTS]
    return [Path(path).resolve() for path in req_files]


def _validate_requirement_paths(req_paths: List[Path]) -> bool:
    """Validate that all requirement files exist."""
    for path in req_paths:
        if not path.exists():
            emit_line(f'Requirements not found: {format_path(path, SCRIPT_ROOT)}')
            return False
    return True


def _resolve_command() -> Optional[str]:
    """Resolve the pip-audit executable."""
    return require_executable('pip-audit', install_hint='Install pip-audit first.')


def _is_dependency_change(path: str) -> bool:
    """Return True when a path indicates a dependency change."""
    normalized = normalize_slash_path(path)
    if normalized == 'pyproject.toml':
        return True
    if normalized.startswith('packages/') and normalized.endswith('pyproject.toml'):
        return True
    return normalized.startswith('.config/requirements/')


def _should_skip_changed_only(args) -> bool:
    """Return True when changed-only mode can skip pip-audit."""
    base = resolve_diff_base(SCRIPT_ROOT, args.base)
    changed = git_changed_files(SCRIPT_ROOT, base, args.head)
    if changed is None:
        emit_line('Unable to resolve git diff; running full pip-audit.')
        return False
    if not changed:
        return True
    return not any(_is_dependency_change(path) for path in changed)


def _resolve_output_path(output: Optional[Path]) -> Optional[Path]:
    """Resolve the output path for the report."""
    if not output:
        return None
    return ensure_output_file(output)


def _build_args(
    command: str,
    req_paths: List[Path],
    args,
    output_path: Optional[Path],
    cache_dir: Optional[Path],
) -> List[str]:
    """Build the pip-audit command arguments."""
    args_list = [command]
    for req_path in req_paths:
        args_list.extend(['-r', str(req_path)])
    if args.format:
        args_list.extend(['-f', args.format])
    if output_path:
        args_list.extend(['-o', str(output_path)])
    if args.no_deps:
        args_list.append('--no-deps')
    if args.service:
        args_list.extend(['-s', args.service])
    if args.timeout is not None:
        args_list.extend(['--timeout', str(args.timeout)])
    if cache_dir:
        args_list.extend(['--cache-dir', str(cache_dir)])
    if args.progress_spinner:
        args_list.extend(['--progress-spinner', str(args.progress_spinner)])
    return args_list


def _resolve_cache_dir(cache_dir: Optional[Path]) -> Optional[Path]:
    """Resolve the cache directory for pip-audit."""
    if not cache_dir:
        return None
    return ensure_output_dir(cache_dir)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
