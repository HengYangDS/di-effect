#!/usr/bin/env python
"""Construct one governed MCP profile payload from tracked SSOT."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.reporting.output import emit_passthrough
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.mcp.runtime.configuration.projections.payload_rendering import (
    render_profile_payload,
)
from di_effect_tooling.mcp.runtime.configuration.projections.payload_rendering import (
    sanitize_local_payload,
)
from di_effect_tooling.mcp.runtime.configuration.projections.payload_rendering import (
    serialize_payload,
)
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import run_artifact_sync
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Construct a governed MCP profile payload from tracked SSOT.',
    add_completion=False,
)

_PROFILE_OPTION = typer.Option(
    '',
    '--profile',
    help='MCP profile to render. Defaults to the assembly default profile.',
)

_TARGET_OPTION = typer.Option(
    None,
    '--target',
    help='Optional MCP target overlay to apply, such as repo-local or local-client.',
)

_OUTPUT_OPTION = typer.Option(
    None,
    '--output',
    help='Repo-relative or absolute output JSON path. Omit to write JSON to stdout.',
)

_CHECK_OPTION = check_option(
    help_text='Check whether --output is current without writing changes.',
)

_PYTHON_OPTION = typer.Option(
    'python',
    '--python',
    help='Python interpreter used to resolve MCP python when needed.',
)

_MCP_PYTHON_OPTION = typer.Option(
    None,
    '--mcp-python',
    help='Explicit MCP python interpreter.',
)

_ENSURE_VENV_OPTION = typer.Option(
    False,
    '--ensure-venv',
    help='Create the managed MCP venv when it is missing.',
)

_SHARED_CONFIG_OPTION = typer.Option(
    None,
    '--shared-config',
    help='Shared MCP config overlay path override.',
)

_SKIP_SHARED_OPTION = typer.Option(
    False,
    '--skip-shared',
    help='Skip merging the selected shared profile overlay.',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    profile: str = _PROFILE_OPTION,
    target: Optional[str] = _TARGET_OPTION,
    output: Optional[str] = _OUTPUT_OPTION,
    check: bool = _CHECK_OPTION,
    python_cmd: str = _PYTHON_OPTION,
    mcp_python: Optional[str] = _MCP_PYTHON_OPTION,
    ensure_venv_flag: bool = _ENSURE_VENV_OPTION,
    shared_config: Optional[str] = _SHARED_CONFIG_OPTION,
    skip_shared: bool = _SKIP_SHARED_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Construct a profile JSON payload, optionally writing or checking one output."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Public API
# ============================================================================


def build_mcp_profile_payload(
    *,
    root: Path,
    profile: str = '',
    target: Optional[str] = None,
    python_cmd: str = 'python',
    mcp_python: Optional[str] = None,
    ensure_venv_flag: bool = False,
    shared_config: Optional[str] = None,
    skip_shared: bool = False,
) -> Dict[str, object]:
    """Build one MCP profile payload from tracked assembly, catalog, and templates."""
    root_path = Path(root).resolve()
    payload = render_profile_payload(
        root=root_path,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        skip_shared=skip_shared,
        profile=str(profile or ''),
    )
    target_name = str(target or '').strip()
    if not target_name:
        return payload
    return sanitize_local_payload(payload, target=target_name, root=root_path)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    root = repo_root()
    payload = build_mcp_profile_payload(
        root=root,
        profile=str(getattr(args, 'profile', '') or ''),
        target=getattr(args, 'target', None),
        python_cmd=str(getattr(args, 'python_cmd', 'python') or 'python'),
        mcp_python=getattr(args, 'mcp_python', None),
        ensure_venv_flag=bool(getattr(args, 'ensure_venv_flag', False)),
        shared_config=getattr(args, 'shared_config', None),
        skip_shared=bool(getattr(args, 'skip_shared', False)),
    )
    rendered = serialize_payload(payload)
    output = str(getattr(args, 'output', '') or '').strip()
    if not output:
        if bool(getattr(args, 'check', False)):
            emit_line('--check requires --output for MCP profile construction.')
            return 2
        emit_passthrough(rendered, end='')
        return 0
    output_path = resolve_repo_path(root, output)
    return _write_or_check_output(
        output_path,
        rendered,
        check=bool(getattr(args, 'check', False)),
    )


def _write_or_check_output(output_path: Path, rendered: str, *, check: bool) -> int:
    return run_artifact_sync(
        [text_artifact_projection(Path(), output_path, rendered)],
        check=check,
        report=ArtifactCheckReport(
            success_message=f'MCP profile output is up to date: {output_path}',
            failure_header='MCP profile output is out of date. Run di-effect workspace mcp construct-profile',
            failure_message='- {path}',
        ),
        write_message='Constructed MCP profile payload: {path}',
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
