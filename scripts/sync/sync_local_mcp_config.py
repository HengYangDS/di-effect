#!/usr/bin/env python
"""Sync repo-local AI MCP config from SSOT profile rendering."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional

from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp import cli as mcp_cli
from di_effect_tooling.mcp.runtime.config import sanitize_local_client_mcp_payload
from di_effect_tooling.mcp.runtime.spec import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.venv import resolve_mcp_python
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_TARGET = Path('.ai/mcp/mcp.json')
DEFAULT_PROFILE = 'agentic-memory'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync repo-local AI MCP config from SSOT.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    target: str = typer.Option(
        DEFAULT_TARGET.as_posix(),
        '--target',
        help='Repo-local MCP config output path.',
    ),
    profile: str = typer.Option(
        DEFAULT_PROFILE,
        '--profile',
        help='MCP shared overlay profile for the repo-local config.',
    ),
    python_cmd: str = typer.Option(
        'python',
        '--python',
        help='Python interpreter to resolve MCP python when needed.',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    ensure_venv_flag: bool = typer.Option(
        False,
        '--ensure-venv',
        help='Create MCP venv when missing.',
    ),
    shared_config: Optional[str] = typer.Option(
        None,
        '--shared-config',
        help='Shared MCP config overlay path override.',
    ),
    skip_shared: bool = typer.Option(
        False,
        '--skip-shared',
        help='Skip merging the shared MCP profile overlay.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        check=check,
        target=target,
        profile=profile,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        skip_shared=skip_shared,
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
    """Sync the repo-local MCP config file."""
    root = repo_root()
    target_path = _resolve_target_path(root, str(args.target))
    rendered_payload = _render_local_payload(
        root=root,
        python_cmd=str(args.python_cmd),
        mcp_python=args.mcp_python,
        ensure_venv_flag=bool(args.ensure_venv_flag),
        shared_config=args.shared_config,
        skip_shared=bool(args.skip_shared),
        profile=str(args.profile),
    )
    payload = _sanitize_local_payload(rendered_payload)
    rendered = _serialize_payload(payload)
    current = read_text_optional(target_path, encoding='utf-8-sig', default='')
    if current == rendered:
        emit_line('Repo-local MCP config already up to date:', str(target_path))
        return 0
    if bool(args.check):
        emit_line('Repo-local MCP config is out of date. Run scripts.sync.sync_local_mcp_config')
        emit_line('-', str(target_path))
        return 1
    write_text(target_path, rendered, encoding='utf-8', ensure_parent=True, newline='\n')
    emit_line('Updated repo-local MCP config:', str(target_path))
    return 0


def _resolve_target_path(root: Path, raw_target: str) -> Path:
    """Resolve the configured output path against the repo root when needed."""
    target = Path(raw_target).expanduser()
    if target.is_absolute():
        return target.resolve()
    return (root / target).resolve()


def _sanitize_local_payload(payload: Dict[str, object]) -> Dict[str, object]:
    """Apply repo-local safety overrides for MCP servers with known local issues."""
    sanitized = sanitize_local_client_mcp_payload(payload)
    if sanitized is None:
        return payload
    return sanitized


def _render_local_payload(
    *,
    root: Path,
    python_cmd: str,
    mcp_python: Optional[str],
    ensure_venv_flag: bool,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: str,
) -> Dict[str, object]:
    """Render one repo-local MCP payload from the shared SSOT configuration."""
    assembly = mcp_cli._load_mcp_assembly_or_exit(root=root)  # noqa: SLF001
    runtime_spec = load_mcp_runtime_spec(root=root)
    resolved_python = resolve_mcp_python(
        str(root),
        mcp_python,
        python_cmd,
        ensure_venv_flag,
        spec=runtime_spec,
    )
    template, shared = mcp_cli._load_template_and_shared_overlay(  # noqa: SLF001
        repo_root=str(root),
        mcp_python=resolved_python,
        shared_config=shared_config,
        skip_shared=skip_shared,
        profile=profile,
        assembly=assembly,
    )
    merged = mcp_cli._merge_template_with_shared(template=template, shared=shared)  # noqa: SLF001
    mcp_cli._assert_no_unresolved_template_vars(merged, source='repo-local MCP payload')  # noqa: SLF001
    mcp_cli._assert_memory_db_path_hygiene(  # noqa: SLF001
        merged,
        root=root,
        source='repo-local MCP payload',
    )
    return merged


def _serialize_payload(payload: Dict[str, object]) -> str:
    """Serialize one rendered MCP payload into stable JSON text."""
    return json.dumps(payload, indent=2) + '\n'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI application."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
