#!/usr/bin/env python
"""Sync generated MCP pkgdata component overlays from catalog SSOT."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional

from di_effect_stdlib.config.loaders.files import dump_json_mapping
from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.catalog import load_mcp_catalog
from di_effect_tooling.mcp.runtime.materialization import materialize_catalog_resource_payloads
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
PKGDATA_MCP_DIR = Path('packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp')
GENERATED_PKGDATA_GLOB = 'mcp*.shared.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync generated MCP pkgdata component overlays from catalog SSOT.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync MCP pkgdata component overlays."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        check=check,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run MCP pkgdata sync."""
    root = repo_root()
    catalog = load_mcp_catalog(root=root)
    rendered_outputs = _render_pkgdata_outputs(catalog)
    return _sync_pkgdata(root, check=bool(args.check), rendered_outputs=rendered_outputs)


def _render_pkgdata_outputs(catalog) -> Dict[str, str]:  # noqa: ANN001
    """Render JSON text for all generated MCP component resources."""
    outputs: Dict[str, str] = {}
    for resource_name, payload in sorted(materialize_catalog_resource_payloads(catalog).items()):
        outputs[resource_name] = _serialize_payload(payload)
    return outputs


def _sync_pkgdata(
    root: Path,
    *,
    check: bool,
    rendered_outputs: Dict[str, str],
) -> int:
    """Sync generated pkgdata component overlays under the package resource tree."""
    pkgdata_dir = (root / PKGDATA_MCP_DIR).resolve()
    expected_names = set(rendered_outputs.keys())
    removed_stale_targets = []
    removed_targets = []

    for path in sorted(pkgdata_dir.glob(GENERATED_PKGDATA_GLOB)):
        if path.name in expected_names:
            continue
        if check:
            removed_stale_targets.append(path)
            continue
        path.unlink()
        removed_targets.append(path)

    stale_targets = []
    updated_targets = []
    for resource_name, rendered in sorted(rendered_outputs.items()):
        target_path = (pkgdata_dir / resource_name).resolve()
        current = read_text_optional(target_path, encoding='utf-8', default='')
        if current == rendered:
            continue
        if check:
            stale_targets.append(target_path)
            continue
        write_text(target_path, rendered, encoding='utf-8', ensure_parent=True, newline='\n')
        updated_targets.append(target_path)

    if check:
        if removed_stale_targets or stale_targets:
            if removed_stale_targets:
                emit_line('Legacy/generated MCP pkgdata overlays are still present.')
                for path in removed_stale_targets:
                    emit_line(f'- {path}')
            emit_line(
                'MCP pkgdata component overlays are out of date. Run scripts/sync/sync_mcp_pkgdata.py'
            )
            for path in stale_targets:
                emit_line(f'- {path}')
            return 1
        emit_line('MCP pkgdata component overlays are up to date.')
        return 0

    if removed_targets:
        emit_line('Removed stale MCP pkgdata component overlays:')
        for path in removed_targets:
            emit_line(f'- {path}')
    if updated_targets:
        emit_line('Updated MCP pkgdata component overlays:')
        for path in updated_targets:
            emit_line(f'- {path}')
    else:
        emit_line('MCP pkgdata component overlays already up to date.')
    return 0


def _serialize_payload(payload: Dict[str, object]) -> str:
    """Serialize one materialized MCP payload with stable JSON formatting."""
    return dump_json_mapping(payload, indent=2, ensure_ascii=True, sort_keys=False) + '\n'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
