"""Package-owned CLI for scoped pre-commit execution.

Responsibility: expose the canonical scoped pre-commit command without script wrappers.
Usage: invoke via ``di-effect repo pre-commit scoped``.
Boundary: CLI binding only; scope planning and subprocess behavior stay in ``repo.pre_commit.scoped``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.pre_commit.scoped as scoped_pre_commit
from di_effect_tooling.cli.runtime_support.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG_RELATIVE = scoped_pre_commit.DEFAULT_CONFIG_RELATIVE

# ============================================================================
# CLI
# ============================================================================

_PRE_COMMIT_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG_RELATIVE.as_posix(),
    '--pre-commit-config',
    help='Pre-commit config file path. Defaults to .pre-commit-fast.yaml.',
)
_HOOK_STAGE_OPTION = typer.Option(
    'pre-commit',
    '--hook-stage',
    help='Hook stage passed through to pre-commit.',
)
_HOOK_OPTION = typer.Option(
    None,
    '--hook',
    help='Optional specific hook id or alias.',
)
_FILES_OPTION = typer.Option(
    None,
    '--files',
    help='Explicit repo-relative file. Repeat the option to pass multiple files.',
)
_VERBOSE_OPTION = typer.Option(
    False,
    '--verbose',
    help='Enable verbose pre-commit hook output.',
)
_COLOR_OPTION = typer.Option(
    False,
    '--color',
    help='Enable colorized pre-commit output.',
)
_FAIL_FAST_OPTION = typer.Option(
    False,
    '--fail-fast',
    help='Stop after the first failing hook.',
)
_SHOW_DIFF_ON_FAILURE_OPTION = typer.Option(
    False,
    '--show-diff-on-failure',
    help='Let pre-commit print the final git diff on failure.',
)

# ============================================================================
# Public API
# ============================================================================


def run(
    ctx: typer.Context,
    pre_commit_config: str = _PRE_COMMIT_CONFIG_OPTION,
    hook_stage: str = _HOOK_STAGE_OPTION,
    hook: Optional[str] = _HOOK_OPTION,
    files: Optional[List[str]] = _FILES_OPTION,
    verbose: bool = _VERBOSE_OPTION,
    color: bool = _COLOR_OPTION,
    fail_fast: bool = _FAIL_FAST_OPTION,
    show_diff_on_failure: bool = _SHOW_DIFF_ON_FAILURE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one scoped pre-commit invocation."""
    return run_prepared_command(
        locals(),
        rename={'pre_commit_config': 'config'},
        overrides={'files': _resolve_cli_files(ctx, files)},
        runner=scoped_pre_commit.run,
        script_path=_entrypoint_script_path(),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_cli_files(ctx: typer.Context, files: Optional[List[str]]) -> List[str]:
    explicit = list(files or [])
    trailing = [str(token) for token in list(ctx.args or []) if str(token)]
    if not trailing:
        return explicit
    unsupported = [token for token in trailing if token.startswith('-')]
    if unsupported:
        message = 'Unexpected extra option(s): {}. Use repeated --files entries for explicit scope.'.format(
            ' '.join(unsupported)
        )
        raise ValueError(message)
    if not explicit:
        raise ValueError(
            'Unexpected positional arguments. Use --files to pass explicit scope files.'
        )
    return [*explicit, *trailing]


# ============================================================================
# Module State
# ============================================================================

app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Run pre-commit on a file-scoped manifest without repository-wide git diff probes.',
    command=run,
    command_kwargs={'context_settings': {'allow_extra_args': True}},
    default_script_path=Path(__file__),
)

# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    entrypoint_path: Optional[Path] = None,
) -> int:
    """CLI entrypoint."""
    return _run_command(argv=argv, entrypoint_path=entrypoint_path)
