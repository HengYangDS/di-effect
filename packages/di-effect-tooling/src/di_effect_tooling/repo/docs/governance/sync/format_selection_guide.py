#!/usr/bin/env python
"""Sync JSON allowlist table in the format selection guide."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import build_check_command
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args  # noqa: F401
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Types and Constants
# ============================================================================

DOC_PATH = Path('docs/guides/reference/format-selection-guide.md')
ALLOWLIST_START = '<!-- format-json-allowlist:start -->'
ALLOWLIST_END = '<!-- format-json-allowlist:end -->'
DEFAULT_CHECK = False
_FORMAT_SELECTION_POLICY_ENV = 'DI_EFFECT_FORMAT_SELECTION_POLICY_PATH'
_FORMAT_SELECTION_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/format_selection.toml')
FILE_METADATA: Dict[str, Tuple[str, str]] = {
    'docs/_meta/agent_manifest.json': (
        'Generated',
        'DocOS stable-path and machine-doc manifest export.',
    ),
    'docs/_meta/catalog.json': ('Generated', 'DocOS registry and collection catalog export.'),
    '.config/tooling/control_plane/team/role-matrix.template.json': (
        'Tool-bound',
        'Agent team role matrix template.',
    ),
    '.ai/mcp/mcp.json': ('Tool-bound', 'Local MCP client configuration.'),
    '.config/lint/markdown/mermaid.json': ('Tool-bound', 'Mermaid CLI config.'),
    '.config/lint/markdown/mermaid.puppeteer.json': (
        'Tool-bound',
        'Puppeteer launch config for Mermaid rendering.',
    ),
    'docs/_meta/agent_directives/command_plane_convergence.json': (
        'Governance',
        'Active repo-wide command-plane directive payload.',
    ),
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix(): (
        'Generated',
        'Command-plane registry catalog exported for the packaged CLI surface.',
    ),
    'packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json': (
        'Generated',
        'Export from TOML registry.',
    ),
    'resources/locks/format-compliance.lock.json': (
        'Lock',
        'Tracked format compliance reference snapshot.',
    ),
    'resources/locks/release.lock.json': ('Lock', 'Deterministic machine output.'),
    'resources/packs/examples/manifest.json': ('Dual-format', 'JSON export of TOML manifest.'),
    'resources/registry/resources.json': ('Registry', 'Generated resource registry.'),
    'rules/lint/module_layout.schema.json': ('Tool artifacts', 'Lint schema.'),
    'system/kernel.schema.json': ('Schema', 'Governance kernel graph schema.'),
    'system/routing.schema.json': ('Schema', 'Governance subject-routing schema.'),
    'tests/allure_categories.json': ('Tool-bound', 'Allure configuration.'),
    'tools/likec4/package.json': ('Tool-bound', 'Node package metadata.'),
    'tools/likec4/package-lock.json': ('Tool-bound', 'Node lockfile.'),
    'tools/mcp/mcp.example.json': (
        'Generated',
        'Base MCP template example generated from packaged template source.',
    ),
    'tools/mcp/mcp.shared.example.json': (
        'Generated',
        'Shared MCP overlay example generated from packaged template source.',
    ),
    'tools/mcp/mcp.gitlab.shared.example.json': (
        'Generated',
        'GitLab-first MCP shared overlay example generated from packaged overlay.',
    ),
    'tools/mcp/mcp.docs.shared.example.json': (
        'Generated',
        'Docs MCP segment example generated from packaged overlay.',
    ),
    'tools/mcp/mcp.memory-base.shared.example.json': (
        'Generated',
        'Memory-base MCP segment example generated from packaged overlay.',
    ),
    'tools/mcp/mcp.memory.shared.example.json': (
        'Generated',
        'Memory MCP segment example generated from packaged overlay.',
    ),
    'tools/mcp/mcp.skills.shared.example.json': (
        'Generated',
        'Skills MCP segment example generated from packaged overlay.',
    ),
    'tools/mcp/mcp.data-platform.shared.example.json': (
        'Generated',
        'Data-platform MCP segment example generated from packaged overlay.',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json': (
        'Tool-bound',
        'MCP client configuration template.',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json': (
        'Generated',
        'Shared MCP client configuration overlay materialized from the MCP catalog SSOT.',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json': (
        'Generated',
        'Docs MCP segment overlay materialized from the MCP catalog SSOT.',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json': (
        'Generated',
        'Memory-base MCP segment overlay materialized from the MCP catalog SSOT.',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json': (
        'Generated',
        'Memory MCP segment overlay materialized from the MCP catalog SSOT.',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json': (
        'Generated',
        'Skills MCP segment overlay materialized from the MCP catalog SSOT.',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json': (
        'Generated',
        'GitLab-first MCP shared overlay materialized from the MCP catalog SSOT.',
    ),
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json': (
        'Generated',
        'Data-platform MCP segment overlay materialized from the MCP catalog SSOT.',
    ),
}
PREFIX_METADATA: Dict[str, Tuple[str, str, str]] = {
    'examples/var/artifacts/': (
        'examples/var/artifacts/**/*.json',
        'Example artifacts',
        'Tracked example runtime artifacts used as deterministic documentation fixtures.',
    ),
    'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/': (
        'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/*.json',
        'Generated',
        'Command-plane registry extension shards packaged with the CLI catalog.',
    ),
    'resources/schema/': ('resources/schema/*.json', 'Schema', 'JSON schemas.'),
    'rules/lint/': (
        'rules/lint/**/*.json',
        'Tool artifacts',
        'Lint schemas and custom rule artifacts.',
    ),
    'tests/snapshots/': ('tests/snapshots/**/*.json', 'Snapshots', 'Test artifacts.'),
    'tools/likec4/': ('tools/likec4/**/*.json', 'Tool-bound', 'Node tooling artifacts.'),
    'tools/monitoring/grafana/dashboards/': (
        'tools/monitoring/grafana/dashboards/*.json',
        'Tool-bound',
        'Grafana dashboard provisioning.',
    ),
}

# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=1)
def _json_allowlist_state() -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    payload = load_toml_policy_strict(
        env_key=_FORMAT_SELECTION_POLICY_ENV,
        default_rel=_FORMAT_SELECTION_POLICY_DEFAULT_PATH,
    )
    json_table = payload.get('json')
    if not isinstance(json_table, dict):
        raise TypeError('Expected [json] table in format selection policy payload')
    return (
        _normalized_rel_paths(json_table.get('allowed_files')),
        _normalized_prefixes(json_table.get('allowed_prefixes')),
    )


def _normalized_rel_paths(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list[str], got {type(raw).__name__}')
    return tuple(
        sorted(
            {
                token
                for token in (normalize_rel_path(item) for item in raw if isinstance(item, str))
                if token
            }
        )
    )


def _normalized_prefixes(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list[str], got {type(raw).__name__}')
    return tuple(
        sorted(
            {
                str(item).replace('\\', '/').strip()
                for item in raw
                if isinstance(item, str) and str(item).strip()
            }
        )
    )


def _ensure_metadata() -> None:
    allowed_files_raw, allowed_prefixes_raw = _json_allowlist_state()
    allowed_files = set(allowed_files_raw)
    allowed_prefixes = set(allowed_prefixes_raw)

    missing_files = sorted(allowed_files - set(FILE_METADATA))
    extra_files = sorted(set(FILE_METADATA) - allowed_files)
    missing_prefixes = sorted(allowed_prefixes - set(PREFIX_METADATA))
    extra_prefixes = sorted(set(PREFIX_METADATA) - allowed_prefixes)

    if missing_files:
        raise SystemExit(f'Missing FILE_METADATA entries: {", ".join(missing_files)}')
    if extra_files:
        raise SystemExit(f'Extra FILE_METADATA entries: {", ".join(extra_files)}')
    if missing_prefixes:
        raise SystemExit(f'Missing PREFIX_METADATA entries: {", ".join(missing_prefixes)}')
    if extra_prefixes:
        raise SystemExit(f'Extra PREFIX_METADATA entries: {", ".join(extra_prefixes)}')


def _format_table() -> List[str]:
    allowed_files, allowed_prefixes = _json_allowlist_state()
    lines = [
        '| Path | Scope | Classification | Rationale |',
        '| --- | --- | --- | --- |',
    ]

    for path in allowed_files:
        classification, rationale = FILE_METADATA[path]
        lines.append(
            f'| [`{path}`]({_relative_doc_link(path)}) | file | {classification} | {rationale} |'
        )

    for prefix in allowed_prefixes:
        display, classification, rationale = PREFIX_METADATA[prefix]
        lines.append(f'| `{display}` | prefix | {classification} | {rationale} |')

    return lines


def _relative_doc_link(repo_relative_path: str) -> str:
    return Path(
        os.path.relpath(str(Path(repo_relative_path)), start=str(DOC_PATH.parent))
    ).as_posix()


def _replace_block(
    lines: List[str], start_marker: str, end_marker: str, block_lines: List[str]
) -> List[str]:
    output: List[str] = []
    in_block = False
    replaced = False
    for line in lines:
        if line.strip() == start_marker:
            output.append(line)
            output.extend(block_lines)
            in_block = True
            replaced = True
            continue
        if line.strip() == end_marker:
            in_block = False
            output.append(line)
            continue
        if in_block:
            continue
        output.append(line)
    if not replaced:
        raise SystemExit(f'Marker not found: {start_marker}')
    if in_block:
        raise SystemExit(f'End marker not found: {end_marker}')
    return output


def _sync_doc(root: Path, *, check: bool) -> int:
    doc_path = (root / DOC_PATH).resolve()
    config_dir = resolve_mdformat_config_dir(root)
    content, lines = read_text_lines(doc_path, encoding='utf-8')

    _ensure_metadata()
    table = _format_table()

    updated_lines = _replace_block(lines, ALLOWLIST_START, ALLOWLIST_END, table)
    updated = '\n'.join(updated_lines)
    if content.endswith('\n'):
        updated += '\n'

    formatted = format_strict_markdown(doc_path, updated, config_dir=config_dir)

    if check:
        if formatted != content:
            emit_line(f'{doc_path} is out of date.', file=sys.stderr)
            return 1
        emit_line(f'{doc_path} is up to date.')
        return 0

    if formatted != content:
        write_text_path(doc_path, formatted, encoding='utf-8', newline='\n')
        emit_line(f'Updated {doc_path}')
    else:
        emit_line(f'No changes needed for {doc_path}')
    return 0


def _run(args: object) -> int:
    root = repo_root()
    return _sync_doc(root, check=bool(getattr(args, 'check', False)))


# ============================================================================
# Module State
# ============================================================================

app, run = build_check_command(
    app_help='Sync format selection guide allowlist table.',
    check_help='Check without writing changes.',
    runner=_run,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
