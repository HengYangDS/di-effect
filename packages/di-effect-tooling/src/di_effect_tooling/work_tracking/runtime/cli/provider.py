"""Report work-tracking provider status and readiness.

Responsibility: expose the canonical provider-status command for the public command plane.
Usage: invoke via ``di-effect repo check runtime work-tracking provider-status``.
Boundary: CLI option binding and package dispatch only; runtime stays in ``work_tracking.runtime.status``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence

import di_effect_tooling.work_tracking.runtime.status as provider_status_runtime
from di_effect_tooling.cli.runtime_support.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.contracts.env_file import no_env_file_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Public API
# ============================================================================


def command(
    ctx: typer.Context,
    provider: Optional[str] = typer.Option(
        provider_status_runtime.DEFAULTS.provider,
        '--provider',
        help='Provider override (gitlab, control_plane).',
    ),
    require_ready: bool = typer.Option(
        provider_status_runtime.DEFAULTS.require_ready,
        '--require-ready',
        help='Fail when required provider environment variables are missing.',
    ),
    require_runtime: bool = typer.Option(
        provider_status_runtime.DEFAULTS.require_runtime,
        '--require-runtime/--allow-runtime-unreachable',
        help='Fail when the provider uses a local runtime endpoint that is unreachable.',
    ),
    runtime_timeout: float = typer.Option(
        provider_status_runtime.DEFAULTS.runtime_timeout,
        '--runtime-timeout',
        help='Timeout in seconds for local runtime endpoint probes.',
    ),
    enforce_single_master: bool = typer.Option(
        provider_status_runtime.DEFAULTS.enforce_single_master,
        '--enforce-single-master/--allow-non-master',
        help='Enforce single-master control-plane authority.',
    ),
    allow_adapter_mode: bool = typer.Option(
        provider_status_runtime.DEFAULTS.allow_adapter_mode,
        '--allow-adapter-mode/--disallow-adapter-mode',
        help='Allow adapter-only providers for non-authoritative execution modes.',
    ),
    mcp_profile: Optional[str] = typer.Option(
        provider_status_runtime.DEFAULTS.mcp_profile,
        '--mcp-profile',
        help='Optional MCP profile to validate provider compatibility.',
    ),
    env_file: str = env_file_option(
        default=provider_status_runtime.DEFAULTS.env_file,
        help_text='Dotenv file path for provider readiness and runtime checks.',
    ),
    no_env_file: bool = no_env_file_option(
        default=provider_status_runtime.DEFAULTS.no_env_file,
        help_text='Skip dotenv overlay and use process env only.',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        provider_status_runtime.DEFAULTS.use_mcp_auth_token_fallback,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help='Reserved no-op flag for CLI compatibility stability.',
    ),
    json_output: bool = typer.Option(
        provider_status_runtime.DEFAULTS.json_output,
        '--json-output',
        help='Emit structured JSON payload.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the provider-status command."""
    return run_prepared_command(
        locals(),
        runner=provider_status_runtime.run,
        script_path=_entrypoint_script_path(),
    )


# ============================================================================
# Module State
# ============================================================================

app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Report work-tracking provider status from policy and environment.',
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
    return _run_command(argv=argv, entrypoint_path=entrypoint_path)
