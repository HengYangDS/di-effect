#!/usr/bin/env python
"""Report work-tracking provider status from policy and environment."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status
from di_effect_tooling.work_tracking.provider import resolve_work_provider_status
from di_effect_tooling.work_tracking.provider import resolve_work_provider_summary

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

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
        help='Provider override (gitlab, youtrack, decp2).',
    ),
    require_ready: bool = typer.Option(
        False,
        '--require-ready',
        help='Fail when required provider environment variables are missing.',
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
        enforce_single_master=enforce_single_master,
        allow_adapter_mode=allow_adapter_mode,
        mcp_profile=mcp_profile,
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
    payload = resolve_control_plane_lock_status(
        args.provider,
        allow_adapter_mode=bool(args.allow_adapter_mode),
        enforce_single_master=bool(args.enforce_single_master),
    )
    if args.mcp_profile:
        payload.update(_resolve_mcp_profile_compatibility(args.mcp_profile, payload))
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
        emit_line(resolve_work_provider_summary(args.provider))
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
        violations = payload.get('violations')
        if isinstance(violations, list) and violations:
            emit_line('violations={0}'.format('; '.join(str(item) for item in violations)))
    if args.require_ready and not bool(payload.get('ready')):
        emit_line('Work provider is not ready.', file=sys.stderr)
        return 1
    violations = payload.get('violations')
    if isinstance(violations, list) and violations:
        emit_line('Control-plane lock validation failed.', file=sys.stderr)
        return 1
    return 0


def _resolve_mcp_profile_compatibility(profile: str, payload: dict) -> dict:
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
