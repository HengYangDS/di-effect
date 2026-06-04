"""Package-owned CLI surface for docformatter.

Responsibility: expose the canonical docformatter CLI and execute repo-default runs.
Usage: invoke via `di-effect repo check quality docformatter`.
Boundary: CLI binding plus command execution only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Annotated

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import run_cyclopts_prepared_command
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_UNSUPPORTED_PYTHON_VERSION = (3, 14)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.docformatter')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Run docformatter with environment guards.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *args: Annotated[
        str,
        cyclopts.Parameter(
            name='ARGS',
            allow_leading_hyphen=True,
            help='Arguments forwarded to docformatter.',
        ),
    ],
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
    """Run docformatter with environment guards."""
    argv_tail = [str(token) for token in list(args or [])]
    return run_cyclopts_prepared_command(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
        runner=run,
        ignore=('args', 'argv_tail'),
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


def _build_command(argv_tail: list[str] | None) -> list[str]:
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

main = cyclopts_app_main(app)
