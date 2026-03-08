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
from di_effect_tooling.repo.bootstrap import bootstrap_script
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
    payload = resolve_work_provider_status(args.provider)
    if args.json_output:
        emit_line(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True))
    else:
        emit_line(resolve_work_provider_summary(args.provider))
        emit_line(
            'allowed_providers={0}'.format(
                ','.join(str(item) for item in payload.get('allowed_providers', []))
            )
        )
    if args.require_ready and not bool(payload.get('ready')):
        emit_line('Work provider is not ready.', file=sys.stderr)
        return 1
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
