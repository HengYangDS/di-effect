"""Package-owned CLI surface for Ruff.

Responsibility: expose the canonical Ruff CLI surface and execute scoped lint/format runs.
Usage: invoke via `di-effect repo check quality ruff`.
Boundary: command execution plus scoped target normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from functools import partial
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import merge_scoped_target_paths
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_SUPPORTED_MODES = frozenset({'check', 'format'})

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Ruff with repo defaults.', add_completion=False)

MODE_ARGUMENT = typer.Argument(
    ...,
    help='Ruff mode to run (`check` or `format`).',
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to lint/format.',
)

CHECK_OPTION = check_option(
    help_text='Pass `--check` when running `ruff format`.',
)

TARGETS_FILE_OPTION = typer.Option(
    None,
    '--targets-file',
    help='File containing newline-delimited target paths.',
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    mode: str = MODE_ARGUMENT,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    check: bool = CHECK_OPTION,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    return run_local_prepared_command(
        locals(),
        runner=run,
        post_prepare=partial(
            apply_scoped_target_paths,
            merge_target_paths=merge_scoped_target_paths,
        ),
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Execute one prepared Ruff payload."""
    if not require_module(
        'ruff',
        install_hint='ruff not installed; install dev requirements to enable',
    ):
        return 1

    mode = _normalize_mode(getattr(args, 'mode', ''))
    if mode is None:
        emit_line('Unsupported Ruff mode. Expected one of: check, format.')
        return 2

    root = repo_root()
    check = bool(getattr(args, 'check', False))
    paths = list(getattr(args, 'paths', None) or [])
    return run_labeled_command(
        _label_for_mode(mode),
        _build_command(mode, paths, check=check),
        cwd=root,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_mode(raw: object) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    return token if token in _SUPPORTED_MODES else None


def _label_for_mode(mode: str) -> str:
    return f'Running ruff {mode}'


def _build_command(mode: str, paths: Iterable[object], *, check: bool) -> List[str]:
    command = [sys.executable, '-m', 'ruff', mode]
    if mode == 'format' and check:
        command.append('--check')
    command.extend(_path_tokens(paths))
    return command


def _path_tokens(paths: Iterable[object]) -> List[str]:
    tokens: List[str] = []
    for raw in paths:
        if isinstance(raw, Path):
            tokens.append(raw.as_posix())
            continue
        token = str(raw).strip()
        if token:
            tokens.append(token)
    return tokens


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
