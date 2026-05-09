"""Package-owned CLI for direct pre-commit execution.

Responsibility: expose the canonical public pre-commit run command.
Usage: invoke via ``di-effect repo pre-commit run``.
Boundary: CLI binding only; execution logic stays in ``repo.pre_commit.run``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.pre_commit.run as direct_pre_commit
from di_effect_tooling.cli.runtime_support.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG_RELATIVE = direct_pre_commit.DEFAULT_CONFIG_RELATIVE

# ============================================================================
# CLI
# ============================================================================

_PRE_COMMIT_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG_RELATIVE.as_posix(),
    '--pre-commit-config',
    help='Pre-commit config file path. Defaults to .pre-commit-fast.yaml.',
)
_ALL_FILES_OPTION = typer.Option(
    False,
    '--all-files',
    help='Run hooks against all tracked files.',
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
    all_files: bool = _ALL_FILES_OPTION,
    hook_stage: str = _HOOK_STAGE_OPTION,
    hook: Optional[str] = _HOOK_OPTION,
    verbose: bool = _VERBOSE_OPTION,
    color: bool = _COLOR_OPTION,
    fail_fast: bool = _FAIL_FAST_OPTION,
    show_diff_on_failure: bool = _SHOW_DIFF_ON_FAILURE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one direct pre-commit invocation."""
    return run_prepared_command(
        locals(),
        rename={'pre_commit_config': 'config'},
        runner=direct_pre_commit.run,
        script_path=_entrypoint_script_path(),
    )


# ============================================================================
# Module State
# ============================================================================

app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Run pre-commit with the canonical repository defaults.',
    command=run,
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
