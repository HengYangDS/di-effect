#!/usr/bin/env python
"""Sync JSON allowlist table in the format selection guide."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.format.policy import JSON_ALLOWED_FILES
from di_effect_tooling.format.policy import JSON_ALLOWED_PREFIXES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

DOC_PATH = Path('packages/di-effect-tooling/docs/format-selection-guide.md')
ALLOWLIST_START = '<!-- format-json-allowlist:start -->'
ALLOWLIST_END = '<!-- format-json-allowlist:end -->'
DEFAULT_CHECK = False

FILE_METADATA: Dict[str, Tuple[str, str]] = {
    'docs/_meta/agent_manifest.json': (
        'Generated',
        'DocOS stable-path and machine-doc manifest export.',
    ),
    'docs/_meta/catalog.json': ('Generated', 'DocOS registry and collection catalog export.'),
    '.config/tooling/agents/team/role-matrix.template.json': (
        'Tool-bound',
        'Agent team role matrix template.',
    ),
    '.ai/mcp/mcp.json': ('Tool-bound', 'Local MCP client configuration.'),
    '.config/lint/markdown/mermaid.json': ('Tool-bound', 'Mermaid CLI config.'),
    'packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json': (
        'Generated',
        'Export from TOML registry.',
    ),
    'resources/locks/format-compliance.baseline.json': (
        'Baseline',
        'Tracked format compliance baseline.',
    ),
    'resources/locks/release.lock.json': ('Lock', 'Deterministic machine output.'),
    'resources/packs/examples/manifest.json': ('Dual-format', 'JSON export of TOML manifest.'),
    'resources/registry/resources.json': ('Registry', 'Generated resource registry.'),
    'rules/lint/module_layout.schema.json': ('Tool artifacts', 'Lint schema.'),
    'system/kernel.schema.json': ('Schema', 'Governance kernel graph schema.'),
    'system/pivot.schema.json': ('Schema', 'Governance pivot-registry schema.'),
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
    'tools/mcp/mcp.youtrack.shared.example.json': (
        'Generated',
        'YouTrack MCP segment example generated from packaged overlay.',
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
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json': (
        'Generated',
        'YouTrack MCP segment overlay materialized from the MCP catalog SSOT.',
    ),
}

PREFIX_METADATA: Dict[str, Tuple[str, str, str]] = {
    'resources/schema/': ('resources/schema/*.json', 'Schema', 'JSON schemas.'),
    'rules/lint/': ('rules/lint/**/*.json', 'Tool artifacts', 'Lint schemas/baselines.'),
    'tests/snapshots/': ('tests/snapshots/**/*.json', 'Snapshots', 'Test artifacts.'),
    'tools/likec4/': ('tools/likec4/**/*.json', 'Tool-bound', 'Node tooling artifacts.'),
    'tools/monitoring/grafana/dashboards/': (
        'tools/monitoring/grafana/dashboards/*.json',
        'Tool-bound',
        'Grafana dashboard provisioning.',
    ),
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync format selection guide allowlist table.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    *,
    check: bool = typer.Option(
        DEFAULT_CHECK,
        '--check',
        help='Check without writing changes.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync the format selection guide allowlist table."""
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


def _ensure_metadata() -> None:
    """Ensure JSON allowlist metadata coverage is complete."""
    allowed_files = set(JSON_ALLOWED_FILES)
    allowed_prefixes = set(JSON_ALLOWED_PREFIXES)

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
    """Format the JSON allowlist table rows."""
    lines = [
        '| Path | Scope | Classification | Rationale |',
        '| --- | --- | --- | --- |',
    ]

    for path in sorted(JSON_ALLOWED_FILES):
        classification, rationale = FILE_METADATA[path]
        lines.append(
            '| [`{0}`]({1}) | file | {2} | {3} |'.format(
                path,
                _relative_doc_link(path),
                classification,
                rationale,
            )
        )

    for prefix in sorted(JSON_ALLOWED_PREFIXES):
        display, classification, rationale = PREFIX_METADATA[prefix]
        lines.append(f'| `{display}` | prefix | {classification} | {rationale} |')

    return lines


def _relative_doc_link(repo_relative_path: str) -> str:
    """Return the guide-relative Markdown link target for one repo-relative path."""
    return Path(
        os.path.relpath(str(Path(repo_relative_path)), start=str(DOC_PATH.parent))
    ).as_posix()


def _replace_block(
    lines: List[str], start_marker: str, end_marker: str, block_lines: List[str]
) -> List[str]:
    """Replace the marked block with new content."""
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
    """Sync the allowlist table into the guide document."""
    doc_path = (root / DOC_PATH).resolve()
    config_dir = resolve_mdformat_config_dir(root)
    content, lines = read_text_lines(doc_path, encoding='utf-8')

    _ensure_metadata()
    table = _format_table()

    updated_lines = _replace_block(lines, ALLOWLIST_START, ALLOWLIST_END, table)
    updated = '\n'.join(updated_lines)
    if content.endswith('\n'):
        updated += '\n'

    formatted = format_markdown(doc_path, updated, config_dir=config_dir)

    if check:
        if formatted != content:
            emit_line(f'{doc_path} is out of date.', file=sys.stderr)
            return 1
        emit_line(f'{doc_path} is up to date.')
        return 0

    if formatted != content:
        write_text(doc_path, formatted, encoding='utf-8', newline='\n')
        emit_line(f'Updated {doc_path}')
    else:
        emit_line(f'No changes needed for {doc_path}')
    return 0


def _run(args) -> int:
    """Run the sync operation."""
    root = repo_root()
    return _sync_doc(root, check=args.check)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
