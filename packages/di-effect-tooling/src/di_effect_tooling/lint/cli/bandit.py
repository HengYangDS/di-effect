"""Package-owned CLI runtime for Bandit security checks.

Responsibility: expose the canonical Bandit CLI surface and execute the repo-standard command.
Usage: invoke from root command-plane bindings, stable script projections, or package workflows.
Boundary: CLI/reporting plus subprocess execution only.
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
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.lint.paths.python import BANDIT_CONFIG
from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.process.commands.discovery import resolve_config_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG = Path(BANDIT_CONFIG)
DEFAULT_OUTPUT = Path('var/reports/security/bandit.json')
DEFAULT_TARGETS = (Path('packages'),)
_RUN_LABEL = 'Running Bandit'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Bandit security checks with repo defaults.', add_completion=False)

_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG,
    '--bandit-config',
    help='Bandit config path.',
)

_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Output report path (format controlled by --format).',
)

_FORMAT_OPTION = typer.Option(
    'json',
    '--format',
    '-f',
    help='Bandit output format.',
)

_TARGETS_ARG = typer.Argument(
    None,
    help='Targets to scan (defaults to packages/ only).',
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    targets: Optional[List[Path]] = _TARGETS_ARG,
    config: Path = _CONFIG_OPTION,
    output: Optional[Path] = _OUTPUT_OPTION,
    format_name: str = _FORMAT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    return run_local_prepared_command(
        locals(),
        runner=run,
        rename={'format_name': 'format'},
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute Bandit with repo-standard defaults."""
    root = repo_root()
    config_path = resolve_repo_path(root, str(args.config))
    config_file = resolve_config_path(config_path, root=root)
    if not config_file:
        return 1

    executable = require_executable('bandit', install_hint='Install bandit first.')
    if not executable:
        return 1

    target_paths = _resolve_targets(root, args.targets)
    output_path = _resolve_output_path(root, args.output)
    command = build_bandit_command(
        executable,
        config_file=config_file,
        targets=target_paths,
        format_name=_string_or_none(args.format),
        output_path=output_path,
    )
    exit_code = run_labeled_command(
        _RUN_LABEL,
        command,
        cwd=root,
        env=apply_pythonpath(),
    )
    if output_path is not None:
        emit_line(f'Output: {format_path(output_path, root)}')
    return exit_code


def build_bandit_command(
    executable: str,
    *,
    config_file: Path,
    targets: Sequence[Path],
    format_name: Optional[str],
    output_path: Optional[Path],
) -> List[str]:
    """Build the canonical Bandit argv."""
    command = [executable, '-c', str(config_file), '-r']
    command.extend(str(path) for path in targets)
    if format_name:
        command.extend(['-f', format_name])
    if output_path is not None:
        command.extend(['-o', str(output_path)])
    return command


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_targets(root: Path, targets: Optional[Sequence[Path]]) -> List[Path]:
    values = targets or list(DEFAULT_TARGETS)
    return [resolve_repo_path(root, str(path)) for path in values]


def _resolve_output_path(root: Path, output: Optional[Path]) -> Optional[Path]:
    if not output:
        return None
    return ensure_output_file(resolve_repo_path(root, str(output)))


def _string_or_none(value: object) -> Optional[str]:
    text = str(value or '').strip()
    return text or None


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
