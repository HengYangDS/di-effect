"""Package-owned CLI surface for pip-audit security checks.

Responsibility: expose the canonical pip-audit CLI and execute repo-standard audits.
Usage: invoke via `di-effect repo check quality pip-audit`.
Boundary: CLI binding plus subprocess execution only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import base_ref_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import head_ref_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.repo.paths.output import ensure_output_dir
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REQUIREMENTS = Path('.config/requirements/requirements-dev.lock')
DEFAULT_OUTPUT = Path('var/reports/security/pip-audit.json')
DEFAULT_CACHE_DIR = Path('var/cache/pip-audit')
DEFAULT_TIMEOUT = 600
_RUN_LABEL = 'Running pip-audit'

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

_CHANGED_ONLY_OPTION = changed_only_option('Skip when no dependency changes are detected.')

_BASE_OPTION = base_ref_option('Base git ref for diff when using --changed-only.')

_HEAD_OPTION = head_ref_option('Head git ref for diff when using --changed-only.')


@app.command('run')
def run_command(
    ctx: typer.Context,
    requirements: Optional[List[Path]] = _REQUIREMENTS_OPTION,
    output: Optional[Path] = _OUTPUT_OPTION,
    format_name: str = _FORMAT_OPTION,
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
    return run_local_prepared_command(
        locals(),
        runner=run,
        rename={'format_name': 'format'},
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute pip-audit with repo-standard defaults."""
    root = repo_root()
    if bool(args.changed_only) and _should_skip_changed_only(root, args):
        emit_line('No dependency changes detected; skipping pip-audit.')
        return 0

    requirement_paths = _resolve_requirements(root, args.requirements)
    if not _validate_requirement_paths(requirement_paths, root):
        return 1

    executable = require_executable('pip-audit', install_hint='Install pip-audit first.')
    if not executable:
        return 1

    output_path = _resolve_output_path(args.output)
    cache_dir = _resolve_cache_dir(args.cache_dir)
    command = build_pip_audit_command(
        executable,
        requirement_paths=requirement_paths,
        format_name=str(args.format),
        output_path=output_path,
        no_deps=bool(args.no_deps),
        service=_string_or_none(args.service),
        timeout=_int_or_none(args.timeout),
        cache_dir=cache_dir,
        progress_spinner=_string_or_none(args.progress_spinner),
    )
    exit_code = run_labeled_command(_RUN_LABEL, command, cwd=root)
    if output_path is not None:
        emit_line(f'Output: {format_path(output_path, root)}')
    return exit_code


def build_pip_audit_command(
    executable: str,
    *,
    requirement_paths: Sequence[Path],
    format_name: str,
    output_path: Optional[Path],
    no_deps: bool,
    service: Optional[str],
    timeout: Optional[int],
    cache_dir: Optional[Path],
    progress_spinner: Optional[str],
) -> List[str]:
    """Build the canonical pip-audit argv."""
    command = [executable]
    for requirement_path in requirement_paths:
        command.extend(['-r', str(requirement_path)])
    if format_name:
        command.extend(['-f', format_name])
    if output_path is not None:
        command.extend(['-o', str(output_path)])
    if no_deps:
        command.append('--no-deps')
    if service:
        command.extend(['-s', service])
    if timeout is not None:
        command.extend(['--timeout', str(timeout)])
    if cache_dir is not None:
        command.extend(['--cache-dir', str(cache_dir)])
    if progress_spinner:
        command.extend(['--progress-spinner', progress_spinner])
    return command


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_requirements(
    root: Path,
    requirements: Optional[Sequence[Path]],
) -> List[Path]:
    requirement_files = requirements or [root / DEFAULT_REQUIREMENTS]
    return [Path(path).resolve() for path in requirement_files]


def _validate_requirement_paths(requirement_paths: Sequence[Path], root: Path) -> bool:
    for path in requirement_paths:
        if not path.exists():
            emit_line(f'Requirements not found: {format_path(path, root)}')
            return False
    return True


def _should_skip_changed_only(root: Path, args: DynamicValue) -> bool:
    base = resolve_diff_base(root, getattr(args, 'base', None))
    changed = git_changed_files(root, base, getattr(args, 'head', None))
    if changed is None:
        emit_line('Unable to resolve git diff; running full pip-audit.')
        return False
    if not changed:
        return True
    return not any(_is_dependency_change(path) for path in changed)


def _is_dependency_change(path: str) -> bool:
    normalized = normalize_slash_path(path)
    if normalized == 'pyproject.toml':
        return True
    if normalized.startswith('packages/') and normalized.endswith('pyproject.toml'):
        return True
    return normalized.startswith('.config/requirements/')


def _resolve_output_path(output: Optional[Path]) -> Optional[Path]:
    if not output:
        return None
    return ensure_output_file(output)


def _resolve_cache_dir(cache_dir: Optional[Path]) -> Optional[Path]:
    if not cache_dir:
        return None
    return ensure_output_dir(cache_dir)


def _string_or_none(value: object) -> Optional[str]:
    text = str(value or '').strip()
    return text or None


def _int_or_none(value: object) -> Optional[int]:
    if value is None or value == '':
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    text = str(value).strip()
    return int(text) if text else None


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
