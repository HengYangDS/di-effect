#!/usr/bin/env python
"""Report work-tracking provider status from policy and environment."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status
from di_effect_tooling.work_tracking.provider import resolve_work_provider_summary
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime_env import load_work_tracking_env
from di_effect_tooling.work_tracking.runtime_probe import render_work_provider_runtime_probe_summary
from di_effect_tooling.work_tracking.runtime_probe import resolve_work_provider_runtime_probe

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Report work-tracking provider status from policy and environment.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    provider: Optional[str] = typer.Option(
        None,
        '--provider',
        help='Provider override (gitlab, youtrack, control_plane).',
    ),
    require_ready: bool = typer.Option(
        False,
        '--require-ready',
        help='Fail when required provider environment variables are missing.',
    ),
    require_runtime: bool = typer.Option(
        False,
        '--require-runtime/--allow-runtime-unreachable',
        help='Fail when the provider uses a local runtime endpoint that is unreachable.',
    ),
    runtime_timeout: float = typer.Option(
        1.0,
        '--runtime-timeout',
        help='Timeout in seconds for local runtime endpoint probes.',
    ),
    enforce_single_master: bool = typer.Option(
        True,
        '--enforce-single-master/--allow-non-master',
        help='Enforce single-master control-plane authority.',
    ),
    allow_adapter_mode: bool = typer.Option(
        False,
        '--allow-adapter-mode/--disallow-adapter-mode',
        help='Allow adapter-only providers for non-authoritative execution modes.',
    ),
    mcp_profile: Optional[str] = typer.Option(
        None,
        '--mcp-profile',
        help='Optional MCP profile to validate provider compatibility.',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Dotenv file path used to overlay authority provider env values.',
    ),
    no_env_file: bool = typer.Option(
        False,
        '--no-env-file',
        help='Skip dotenv overlay and use process env only.',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        True,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
    ),
    json_output: bool = typer.Option(
        False,
        '--json-output',
        help='Emit structured JSON payload.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run provider status check."""
    args = SimpleNamespace(
        provider=provider,
        require_ready=require_ready,
        require_runtime=require_runtime,
        runtime_timeout=runtime_timeout,
        enforce_single_master=enforce_single_master,
        allow_adapter_mode=allow_adapter_mode,
        mcp_profile=mcp_profile,
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
        json_output=json_output,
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
    """Execute provider status reporting."""
    environ, env_overlay = _resolve_provider_environ(args)
    payload = resolve_control_plane_lock_status(
        args.provider,
        allow_adapter_mode=bool(args.allow_adapter_mode),
        enforce_single_master=bool(args.enforce_single_master),
        environ=environ,
    )
    payload.update(
        resolve_work_provider_runtime_probe(
            args.provider,
            environ=environ,
            timeout_seconds=float(getattr(args, 'runtime_timeout', 1.0)),
        )
    )
    payload['env_overlay'] = env_overlay
    if args.mcp_profile:
        payload.update(_resolve_mcp_profile_compatibility(args.mcp_profile))
        selected = str(payload.get('profile_work_tracking_provider', 'none'))
        provider_name = str(payload.get('provider', ''))
        if selected not in ('none', provider_name):
            violations = payload.get('violations')
            if not isinstance(violations, list):
                violations = []
            violations.append(
                'provider does not match MCP profile work_tracking provider: '
                'profile={0} requires={1} got={2}'.format(
                    payload.get('mcp_profile', args.mcp_profile),
                    selected,
                    provider_name,
                )
            )
            payload['violations'] = violations
            payload['allowed_in_current_mode'] = False
            payload['control_plane_locked'] = False
    if args.json_output:
        emit_line(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True))
    else:
        emit_line(resolve_work_provider_summary(args.provider, environ=environ))
        emit_line(
            'allowed_providers={0}'.format(
                ','.join(str(item) for item in payload.get('allowed_providers', []))
            )
        )
        emit_line(
            'single_master_provider={0} control_plane_locked={1}'.format(
                payload.get('single_master_provider'),
                payload.get('control_plane_locked'),
            )
        )
        emit_line('runtime={0}'.format(render_work_provider_runtime_probe_summary(payload)))
        violations = payload.get('violations')
        if isinstance(violations, list) and violations:
            emit_line('violations={0}'.format('; '.join(str(item) for item in violations)))
    if args.require_ready and not bool(payload.get('ready')):
        emit_line('Work provider is not ready.', file=sys.stderr)
        return 1
    if bool(getattr(args, 'require_runtime', False)) and not bool(
        payload.get('runtime_ready', True)
    ):
        emit_line('Work provider runtime is not reachable.', file=sys.stderr)
        return 1
    violations = payload.get('violations')
    if isinstance(violations, list) and violations:
        emit_line('Control-plane lock validation failed.', file=sys.stderr)
        return 1
    return 0


def _resolve_provider_environ(args: SimpleNamespace) -> Tuple[Dict[str, str], Dict[str, object]]:
    """Load the merged provider environment for local-first readiness checks."""
    env_file = str(getattr(args, 'env_file', DEFAULT_ENV_FILE) or DEFAULT_ENV_FILE)
    no_env_file = bool(getattr(args, 'no_env_file', False))
    use_fallback = bool(getattr(args, 'use_mcp_auth_token_fallback', True))
    environ, metadata = load_work_tracking_env(
        root=repo_root(),
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_fallback,
    )
    return environ, {
        'env_file': env_file,
        'no_env_file': no_env_file,
        'use_mcp_auth_token_fallback': use_fallback,
        **metadata,
    }


def _resolve_mcp_profile_compatibility(profile: str) -> dict:
    """Resolve MCP profile compatibility data for one provider payload."""
    root = repo_root()
    assembly = load_mcp_assembly(root=root)
    canonical = assembly.canonical_profile(profile)
    selected = str(assembly.profile_provider_selection(canonical).get('work_tracking', 'none'))
    return {
        'mcp_profile': canonical,
        'profile_work_tracking_provider': selected,
    }


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
