#!/usr/bin/env python
"""Explain one governed MCP profile from tracked assembly truth."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_json_document
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.mcp.runtime.assembly.load import load_mcp_assembly
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Explain an MCP profile from tracked assembly truth.',
    add_completion=False,
)

_PROFILE_OPTION = typer.Option(
    '',
    '--profile',
    help='MCP profile to explain. Defaults to the assembly default profile.',
)


@app.command()
def run(
    ctx: typer.Context,
    profile: str = _PROFILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Emit the resolved provider, component, export, env, and gate plan as JSON."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    assembly = load_mcp_assembly(root=repo_root())
    payload = assembly.explain_profile(str(getattr(args, 'profile', '') or ''))
    emit_json_document(payload, sort_keys=False)
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
