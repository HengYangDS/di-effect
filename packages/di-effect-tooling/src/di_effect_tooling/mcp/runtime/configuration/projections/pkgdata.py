#!/usr/bin/env python
"""Sync generated MCP pkgdata component overlays from catalog SSOT."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import build_check_command
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args  # noqa: F401
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.mcp.runtime.configuration.component_catalog.catalog import McpCatalog
from di_effect_tooling.mcp.runtime.configuration.component_catalog.loading import load_mcp_catalog
from di_effect_tooling.mcp.runtime.templating.materialization import (
    materialize_catalog_resource_payloads,
)
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

PKGDATA_MCP_DIR = Path('packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp')
GENERATED_PKGDATA_GLOB = 'mcp*.shared.json'

# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
    root = repo_root()
    catalog = load_mcp_catalog(root=root)
    rendered_outputs = _render_pkgdata_outputs(catalog)
    return _sync_pkgdata(root, check=bool(args.check), rendered_outputs=rendered_outputs)


def _render_pkgdata_outputs(catalog: McpCatalog) -> Dict[str, str]:
    outputs: Dict[str, str] = {}
    for resource_name, payload in sorted(materialize_catalog_resource_payloads(catalog).items()):
        outputs[resource_name] = _serialize_payload(payload)
    return outputs


def _sync_pkgdata(  # noqa: C901, PLR0912
    root: Path,
    *,
    check: bool,
    rendered_outputs: Dict[str, str],
) -> int:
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
        projection = text_artifact_projection(root, target_path, rendered)
        if not projection.is_mismatched():
            continue
        if check:
            stale_targets.append(target_path)
            continue
        projection.write()
        updated_targets.append(target_path)

    if check:
        if removed_stale_targets or stale_targets:
            if removed_stale_targets:
                emit_line('Stale generated MCP pkgdata overlays are still present.')
                for path in removed_stale_targets:
                    emit_line(f'- {path}')
            emit_line(
                'MCP pkgdata component overlays are out of date. Run di-effect workspace mcp sync-pkgdata'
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
    return dump_json_mapping(payload, indent=2, ensure_ascii=True, sort_keys=False) + '\n'


# ============================================================================
# Module State
# ============================================================================

app, run = build_check_command(
    app_help='Sync generated MCP pkgdata component overlays from catalog SSOT.',
    runner=_run,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
