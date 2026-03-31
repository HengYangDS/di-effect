"""Manage local YouTrack runtime and admin recovery flows."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Sequence

import di_effect_tooling.work_tracking.youtrack_admin_recovery as youtrack_admin_recovery
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import YOUTRACK_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import YOUTRACK_COMPOSE_REL
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from scripts.run import run_work_tracking_provider

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_ACTIONS = frozenset({'start', 'stop', 'restart', 'status', 'doctor', 'recover'})
DEFAULT_ACTION = 'status'
DEFAULT_COMPOSE_FILE = YOUTRACK_COMPOSE_REL
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_PROJECT_NAME = YOUTRACK_COMPOSE_PROJECT_NAME
DEFAULT_RUNTIME_TIMEOUT = 1.0
DEFAULT_RECOVERY_OUTPUT_JSON = youtrack_admin_recovery.DEFAULT_OUTPUT

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Manage local YouTrack runtime and admin recovery flows.', add_completion=False
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    action: str = typer.Argument(DEFAULT_ACTION),
    compose_file: str = typer.Option(
        DEFAULT_COMPOSE_FILE,
        '--compose-file',
        help='Compose file path for the local YouTrack stack.',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Dotenv file path used by docker compose and work-tracking checks.',
    ),
    project_name: str = typer.Option(
        DEFAULT_PROJECT_NAME,
        '--project-name',
        help='Docker compose project name.',
    ),
    build: bool = typer.Option(
        False,
        '--build/--no-build',
        help='Use docker compose --build during start.',
    ),
    require_ready: bool = typer.Option(
        True,
        '--require-ready/--allow-env-drift',
        help='Require YouTrack provider env readiness before doctor/recover.',
    ),
    runtime_timeout: float = typer.Option(
        DEFAULT_RUNTIME_TIMEOUT,
        '--runtime-timeout',
        help='Timeout in seconds for local runtime endpoint probes.',
    ),
    target_login: str = typer.Option(
        youtrack_admin_recovery.DEFAULT_TARGET_LOGIN,
        '--target-login',
        help='Canonical login to inspect or recover.',
    ),
    display_name: str = typer.Option(
        youtrack_admin_recovery.DEFAULT_DISPLAY_NAME,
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
        youtrack_admin_recovery.DEFAULT_PASSWORD_ENV,
        '--password-env',
        help='Environment variable used when --password is omitted.',
    ),
    clear_profile_email: bool = typer.Option(
        True,
        '--clear-profile-email/--keep-profile-email',
        help='Clear the Hub profile email field during doctor/recover.',
    ),
    prune_extra_details: bool = typer.Option(
        True,
        '--prune-extra-details/--keep-extra-details',
        help='Delete extra login/email details so only the canonical login remains.',
    ),
    timeout_seconds: int = typer.Option(
        youtrack_admin_recovery.DEFAULT_TIMEOUT_SECONDS,
        '--timeout-seconds',
        help='HTTP timeout for Hub API calls during doctor/recover.',
    ),
    no_env_file: bool = typer.Option(
        False,
        '--no-env-file',
        help='Skip dotenv overlay and use process env only.',
    ),
    recovery_output_json: str = typer.Option(
        DEFAULT_RECOVERY_OUTPUT_JSON,
        '--recovery-output-json',
        help='Output JSON report path for the admin recovery dry-run/apply step.',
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
    """Run one local YouTrack runtime action."""
    args = SimpleNamespace(
        action=action,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        build=build,
        require_ready=require_ready,
        runtime_timeout=runtime_timeout,
        target_login=target_login,
        display_name=display_name,
        user_id=user_id,
        password=password,
        password_env=password_env,
        clear_profile_email=clear_profile_email,
        prune_extra_details=prune_extra_details,
        timeout_seconds=timeout_seconds,
        no_env_file=no_env_file,
        recovery_output_json=recovery_output_json,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
        extra_args=tuple(str(item) for item in ctx.args),
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Dispatch one runtime or recovery action."""
    action = str(getattr(args, 'action', DEFAULT_ACTION) or '').strip().lower()
    if action not in VALID_ACTIONS:
        raise typer.BadParameter(
            'action must be one of: start, stop, restart, status, doctor, recover'
        )
    if action in {'start', 'stop', 'restart', 'status'}:
        return _run_compose_action(args, action=action)
    require_ready = bool(getattr(args, 'require_ready', True))
    if action == 'recover':
        require_ready = True
    exit_code = run_work_tracking_provider._run(_provider_args(args, require_ready=require_ready))
    if exit_code != 0:
        return exit_code
    try:
        return youtrack_admin_recovery.run(_recovery_args(args, apply=(action == 'recover')))
    except youtrack_admin_recovery.ParameterError as exc:
        raise typer.BadParameter(str(exc)) from exc


def _run_compose_action(args: SimpleNamespace, *, action: str) -> int:
    """Run one docker compose lifecycle action."""
    root = repo_root()
    compose_file = resolve_repo_path(root, str(getattr(args, 'compose_file', DEFAULT_COMPOSE_FILE)))
    env_file = resolve_tools_env_cli_file(root, str(getattr(args, 'env_file', DEFAULT_ENV_FILE)))
    if env_file is None:
        raise typer.BadParameter('env-file must resolve to a tracked tools env file')
    argv = [
        'docker',
        'compose',
        '--env-file',
        _repo_arg_path(root, env_file),
        '--project-name',
        str(getattr(args, 'project_name', DEFAULT_PROJECT_NAME) or DEFAULT_PROJECT_NAME),
        '-f',
        _repo_arg_path(root, compose_file),
    ]
    argv.extend(_compose_action_tokens(action, build=bool(getattr(args, 'build', False))))
    argv.extend(str(item) for item in getattr(args, 'extra_args', ()) if str(item).strip())
    return run_command(argv, cwd=root).returncode


def _provider_args(args: SimpleNamespace, *, require_ready: bool) -> SimpleNamespace:
    """Build provider-status args for doctor/recover gating."""
    return SimpleNamespace(
        provider='youtrack',
        require_ready=require_ready,
        require_runtime=True,
        runtime_timeout=float(getattr(args, 'runtime_timeout', DEFAULT_RUNTIME_TIMEOUT)),
        enforce_single_master=True,
        allow_adapter_mode=False,
        mcp_profile=None,
        env_file=str(getattr(args, 'env_file', DEFAULT_ENV_FILE) or DEFAULT_ENV_FILE),
        no_env_file=bool(getattr(args, 'no_env_file', False)),
        use_mcp_auth_token_fallback=bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
        json_output=False,
    )


def _recovery_args(args: SimpleNamespace, *, apply: bool) -> SimpleNamespace:
    """Build admin recovery args for doctor/recover actions."""
    return SimpleNamespace(
        target_login=str(
            getattr(args, 'target_login', youtrack_admin_recovery.DEFAULT_TARGET_LOGIN)
            or youtrack_admin_recovery.DEFAULT_TARGET_LOGIN
        ),
        display_name=str(getattr(args, 'display_name', '') or ''),
        user_id=str(getattr(args, 'user_id', '') or ''),
        password=str(getattr(args, 'password', '') or ''),
        password_env=str(
            getattr(args, 'password_env', youtrack_admin_recovery.DEFAULT_PASSWORD_ENV)
            or youtrack_admin_recovery.DEFAULT_PASSWORD_ENV
        ),
        clear_profile_email=bool(getattr(args, 'clear_profile_email', True)),
        prune_extra_details=bool(getattr(args, 'prune_extra_details', True)),
        apply=apply,
        timeout_seconds=int(
            getattr(args, 'timeout_seconds', youtrack_admin_recovery.DEFAULT_TIMEOUT_SECONDS)
        ),
        env_file=str(getattr(args, 'env_file', DEFAULT_ENV_FILE) or DEFAULT_ENV_FILE),
        no_env_file=bool(getattr(args, 'no_env_file', False)),
        output_json=str(
            getattr(args, 'recovery_output_json', DEFAULT_RECOVERY_OUTPUT_JSON)
            or DEFAULT_RECOVERY_OUTPUT_JSON
        ),
        use_mcp_auth_token_fallback=bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
    )


def _compose_action_tokens(action: str, *, build: bool) -> Sequence[str]:
    """Return docker compose tokens for one lifecycle action."""
    if action == 'start':
        tokens = ['up', '-d']
        if build:
            tokens.append('--build')
        return tuple(tokens)
    if action == 'stop':
        return ('down',)
    if action == 'restart':
        return ('restart',)
    return ('ps',)


def _repo_arg_path(root: Path, path: Path) -> str:
    """Return one repo-relative CLI path when possible."""
    root_resolved = root.resolve()
    candidate = path.resolve()
    try:
        return candidate.relative_to(root_resolved).as_posix()
    except ValueError:
        return candidate.as_posix()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
