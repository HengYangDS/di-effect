"""Package-owned CLI surface for Ruff.

Responsibility: expose the canonical Ruff CLI surface and execute scoped lint/format runs.
Usage: invoke via `di-effect repo check quality ruff`.
Boundary: command execution plus scoped target normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Iterable
from functools import partial
from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import run_cyclopts_prepared_command
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python.target_files import merge_scoped_target_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_SUPPORTED_MODES = frozenset({'check', 'format'})
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.ruff')
_EXPLICIT_OPTIONS = {
    'check': ('--check',),
    'targets_file': ('--targets-file',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Run Ruff with repo defaults.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    mode: Annotated[
        str,
        cyclopts.Parameter(
            name='MODE',
            help='Ruff mode to run (`check` or `format`).',
        ),
    ],
    /,
    *paths: Annotated[
        Path,
        cyclopts.Parameter(
            name='PATHS',
            help='Files or directories to lint/format.',
        ),
    ],
    check: Annotated[
        bool,
        cyclopts.Parameter(
            name='--check',
            negative=False,
            help='Pass `--check` when running `ruff format`.',
            show_default=False,
        ),
    ] = False,
    targets_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--targets-file',
            help='File containing newline-delimited target paths.',
            show_default=False,
        ),
    ] = None,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the command."""
    return run_cyclopts_prepared_command(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
        runner=run,
        post_prepare=partial(
            apply_scoped_target_paths,
            merge_target_paths=merge_scoped_target_paths,
        ),
        ignore=('mode', 'paths'),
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


def _normalize_mode(raw: object) -> str | None:
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    return token if token in _SUPPORTED_MODES else None


def _label_for_mode(mode: str) -> str:
    return f'Running ruff {mode}'


def _build_command(mode: str, paths: Iterable[object], *, check: bool) -> list[str]:
    command = [sys.executable, '-m', 'ruff', mode]
    if mode == 'format' and check:
        command.append('--check')
    command.extend(_path_tokens(paths))
    return command


def _path_tokens(paths: Iterable[object]) -> list[str]:
    tokens: list[str] = []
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

main = cyclopts_app_main(app)
