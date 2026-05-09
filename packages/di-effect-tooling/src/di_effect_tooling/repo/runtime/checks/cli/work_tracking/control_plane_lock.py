#!/usr/bin/env python
"""Validate single-master work-tracking control-plane lock semantics."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.contracts.env_file import no_env_file_option
import di_effect_tooling.repo.work_tracking.checks.control_plane_lock as control_plane_lock_runtime
from di_effect_tooling.work_tracking.runtime.env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ENV_FILE = control_plane_lock_runtime.DEFAULTS.env_file
DEFAULT_OUTPUT = control_plane_lock_runtime.DEFAULT_OUTPUT

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate single-master work-tracking control-plane lock semantics.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    strict_readiness: bool = typer.Option(
        control_plane_lock_runtime.DEFAULTS.strict_readiness,
        '--strict-readiness',
        help='Require provider readiness (missing env not allowed) in addition to lock semantics.',
    ),
    env_file: str = env_file_option(
        default=control_plane_lock_runtime.DEFAULTS.env_file,
        help_text='Dotenv file path for readiness checks.',
    ),
    no_env_file: bool = no_env_file_option(
        default=control_plane_lock_runtime.DEFAULTS.no_env_file,
        help_text='Skip dotenv overlay and use process env only.',
    ),
    output_json: str = typer.Option(
        control_plane_lock_runtime.DEFAULTS.output_json,
        '--output-json',
        help='Optional JSON report output path (repo-relative when not absolute).',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        control_plane_lock_runtime.DEFAULTS.use_mcp_auth_token_fallback,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run control-plane lock checks."""
    return run_prepared_command(locals(), runner=control_plane_lock_runtime.run)


# ============================================================================
# Module State
# ============================================================================

run_control_plane_lock_check = control_plane_lock_runtime.run_control_plane_lock_check

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
