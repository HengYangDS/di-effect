"""Package-owned CLI for integration stack control.

Responsibility: expose the canonical integration-stack command without script wrappers.
Usage: invoke via ``di-effect repo integration stack``.
Boundary: CLI binding only; compose orchestration stays in ``repo.integration.runtime.stack``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.integration.runtime.stack as integration_stack
from di_effect_tooling.cli.runtime_support.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.evidence.location import evidence_dir_option
from di_effect_tooling.evidence.location import evidence_tag_option

# ============================================================================
# Public API
# ============================================================================


def command(
    ctx: typer.Context,
    action: str = typer.Argument(..., help='Action to run.'),
    env_file: Optional[str] = env_file_option(default=integration_stack.DEFAULTS.env_file),
    compose_file: str = typer.Option(
        integration_stack.DEFAULTS.compose_file,
        '--compose-file',
        help='Docker compose file path.',
    ),
    profile: str = typer.Option(
        integration_stack.DEFAULTS.profile,
        '--profile',
        help='Comma-separated compose profile list.',
    ),
    parallel_limit: str = typer.Option(
        integration_stack.DEFAULTS.parallel_limit,
        '--parallel-limit',
        help='Compose parallel limit.',
    ),
    tail: str = typer.Option(
        integration_stack.DEFAULTS.tail,
        '--tail',
        help='Logs tail line count.',
    ),
    auto_down: bool = typer.Option(
        integration_stack.DEFAULTS.auto_down,
        '--auto-down',
        help='Auto-down stack after action.',
    ),
    evidence_dir: Optional[str] = evidence_dir_option(
        default=integration_stack.DEFAULTS.evidence_dir,
        help_text='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = evidence_tag_option(
        default=integration_stack.DEFAULTS.evidence_tag,
        help_text='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one integration-stack action."""
    return run_prepared_command(
        locals(),
        runner=integration_stack.run,
        script_path=_entrypoint_script_path(),
    )


# ============================================================================
# Module State
# ============================================================================

app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Manage integration docker compose stack.',
    command=command,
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
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
    return _run_command(argv=argv, entrypoint_path=entrypoint_path)
