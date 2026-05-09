"""Package-owned CLI surface for docformatter.

Responsibility: expose the canonical docformatter CLI and execute repo-default runs.
Usage: invoke via `di-effect repo check quality docformatter`.
Boundary: CLI binding plus command execution only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_UNSUPPORTED_PYTHON_VERSION = (3, 14)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run docformatter with environment guards.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run docformatter with environment guards."""
    argv_tail = [str(token) for token in list(ctx.args or [])]
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Execute one prepared docformatter payload."""
    if sys.version_info >= _UNSUPPORTED_PYTHON_VERSION:
        emit_line('Docformatter skipped: unsupported Python version >= 3.14')
        return 0
    if not require_module(
        'docformatter',
        install_hint='Docformatter not installed; install dev requirements to enable',
    ):
        return 1
    root = repo_root()
    return run_labeled_command(
        'Running docformatter',
        _build_command(getattr(args, 'argv_tail', None)),
        cwd=root,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_command(argv_tail: Optional[List[str]]) -> List[str]:
    command = [
        sys.executable,
        '-m',
        'docformatter',
        '--in-place',
        '--config',
        'pyproject.toml',
    ]
    command.extend(list(argv_tail or []))
    return command


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
