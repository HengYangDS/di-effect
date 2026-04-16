#!/usr/bin/env python
"""Recover one local YouTrack Hub admin login into a canonical single-login state."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import di_effect_tooling.work_tracking.youtrack_admin_recovery as recovery_module
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================


def _apply_cli_options(ctx: typer.Context, args: SimpleNamespace) -> SimpleNamespace:
    """Apply global CLI options to the parsed args (Compatibility helper)."""
    values = dict(vars(args))
    config_path = values.pop('config_path', None)
    config_section = values.pop('config_section', None)
    log_json = bool(values.pop('log_json', False))
    return prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **values,
    )


def _normalize_option_value(value: object, default: object) -> object:
    """Return direct-call values with Typer OptionInfo placeholders collapsed."""
    option_info_type = getattr(getattr(typer, 'models', None), 'OptionInfo', None)
    if option_info_type is not None and isinstance(value, option_info_type):
        return default
    return value


app = typer.Typer(
    help='Recover one local YouTrack admin login into a canonical single-login state.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    target_login: str = typer.Option(
        recovery_module.DEFAULT_TARGET_LOGIN,
        '--target-login',
        help='Canonical login to recover.',
    ),
    display_name: str = typer.Option(
        recovery_module.DEFAULT_DISPLAY_NAME,
        '--display-name',
        help='Canonical display name. Defaults to the target login when omitted.',
    ),
    user_id: str = typer.Option(
        '',
        '--user-id',
        help='Optional explicit Hub user id override.',
    ),
    password: str = typer.Option(
        '',
        '--password',
        help='Target password to verify or reset onto the canonical login detail.',
    ),
    password_env: str = typer.Option(
        recovery_module.DEFAULT_PASSWORD_ENV,
        '--password-env',
        help='Environment variable used when --password is omitted.',
    ),
    clear_profile_email: bool = typer.Option(
        True,
        '--clear-profile-email/--keep-profile-email',
        help='Clear the Hub profile email field.',
    ),
    prune_extra_details: bool = typer.Option(
        True,
        '--prune-extra-details/--keep-extra-details',
        help='Delete extra login/email details so only the canonical login remains.',
    ),
    apply: bool = typer.Option(
        False,
        '--apply',
        help='Apply recovery mutations. Without this flag, emit a dry-run report only.',
    ),
    timeout_seconds: int = typer.Option(
        recovery_module.DEFAULT_TIMEOUT_SECONDS,
        '--timeout-seconds',
        help='HTTP timeout for Hub API calls.',
    ),
    env_file: str = typer.Option(
        recovery_module.DEFAULT_ENV_FILE,
        '--env-file',
        help='Dotenv file path used to overlay runtime env values.',
    ),
    no_env_file: bool = typer.Option(
        False,
        '--no-env-file',
        help='Skip loading env file overlay and use process env only.',
    ),
    output_json: str = typer.Option(
        recovery_module.DEFAULT_OUTPUT,
        '--output-json',
        help='Output JSON report path.',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        True,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run local YouTrack admin recovery or dry-run reporting."""
    args = SimpleNamespace(
        target_login=_normalize_option_value(target_login, recovery_module.DEFAULT_TARGET_LOGIN),
        display_name=_normalize_option_value(display_name, recovery_module.DEFAULT_DISPLAY_NAME),
        user_id=_normalize_option_value(user_id, ''),
        password=_normalize_option_value(password, ''),
        password_env=_normalize_option_value(password_env, recovery_module.DEFAULT_PASSWORD_ENV),
        clear_profile_email=_normalize_option_value(clear_profile_email, True),
        prune_extra_details=_normalize_option_value(prune_extra_details, True),
        apply=_normalize_option_value(apply, False),
        timeout_seconds=_normalize_option_value(
            timeout_seconds, recovery_module.DEFAULT_TIMEOUT_SECONDS
        ),
        env_file=_normalize_option_value(env_file, recovery_module.DEFAULT_ENV_FILE),
        no_env_file=_normalize_option_value(no_env_file, False),
        output_json=_normalize_option_value(output_json, recovery_module.DEFAULT_OUTPUT),
        use_mcp_auth_token_fallback=_normalize_option_value(use_mcp_auth_token_fallback, True),
        config_path=_normalize_option_value(config_path, None),
        config_section=_normalize_option_value(config_section, None),
        log_json=_normalize_option_value(log_json, False),
    )
    if int(args.timeout_seconds) < 1:
        raise typer.BadParameter('timeout-seconds must be >= 1')
    if not str(args.target_login or '').strip():
        raise typer.BadParameter('target-login must not be empty')
    prepared_args = _apply_cli_options(
        ctx,
        args,
    )
    if prepared_args is not None:
        args = prepared_args
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute local YouTrack admin recovery."""
    return recovery_module.run(args)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
