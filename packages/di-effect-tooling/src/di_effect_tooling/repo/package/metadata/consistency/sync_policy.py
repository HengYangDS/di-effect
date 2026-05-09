#!/usr/bin/env python
"""Sync package metadata policy extras tables from package pyprojects."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import base_ref_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import head_ref_option
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.package.inventory.dependencies import (
    extract_package_optional_dependencies,
)
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.python.target_files import apply_scoped_target_strings
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DOC_PATH = Path('docs/guides/reference/package-metadata-policy.md')
SHARED_START = '<!-- extras-shared:start -->'
SHARED_END = '<!-- extras-shared:end -->'
PER_PACKAGE_START = '<!-- extras-per-package:start -->'
PER_PACKAGE_END = '<!-- extras-per-package:end -->'
EXTRA_NOTES = {
    'delta': 'Delta Lake adapters and writers.',
    'dolphindb': 'DolphinDB connectors and integration probes.',
    'fsspec': 'Filesystem abstraction helpers for local and remote paths.',
    'great_expectations': 'Data quality expectations and validation suites.',
    'kafka': 'Streaming clients and adapters.',
    'logging': 'Structured logging helpers.',
    'mcp': 'MCP adapters.',
    'mssql': 'Microsoft SQL Server connectors.',
    'mysql': 'MySQL connectors.',
    'orjson': 'Fast JSON serialization.',
    'pydantic': 'Pydantic validation helpers.',
    'pandas': 'Dataframe adapters.',
    'polars': 'Polars dataframe adapters.',
    'postgres': 'Postgres connectors.',
    'pyarrow': 'Arrow/Parquet/Feather table adapters.',
    'rabbitmq': 'RabbitMQ client adapters.',
    'redis': 'Redis protocol connectors and caching (Dragonfly compatible).',
    'rx': 'Reactive stream adapters and backpressure helpers.',
    'soda': 'Data quality scanning and monitoring helpers.',
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync package metadata policy extras tables.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional explicit changed paths (from pre-commit).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[str]] = PATHS_ARGUMENT,
    check: bool = check_option(help_text='Check without writing changes.'),
    changed_only: bool = changed_only_option('Limit check to changed package metadata/doc inputs.'),
    base: Optional[str] = base_ref_option('Base git ref for changed-only mode.'),
    head: Optional[str] = head_ref_option('Head git ref for changed-only mode.'),
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync package metadata policy tables."""
    return run_local_prepared_command(
        locals(),
        overrides={'paths': list(paths or [])},
        post_prepare=apply_scoped_target_strings,
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _extract_extras(package: PackageRecord) -> List[str]:
    extras = [key for key in extract_package_optional_dependencies(package) if key != 'all']
    return sorted(extras)


def _collect_extras(root: Path) -> Dict[str, List[str]]:
    extras_by_package: Dict[str, List[str]] = {}
    for package in collect_package_records_or_raise(root=root):
        extras_by_package[package.name] = _extract_extras(package)
    return extras_by_package


def _is_relevant_changed_path(rel_path: str) -> bool:
    normalized = rel_path.replace('\\', '/')
    if normalized == DOC_PATH.as_posix():
        return True
    return normalized.startswith('packages/') and normalized.endswith('/pyproject.toml')


def _resolve_relevant_changed_paths(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
    paths: Optional[Sequence[str]] = None,
) -> Optional[List[str]]:
    changed = (
        list(paths)
        if paths
        else git_changed_files(
            root,
            base,
            head,
            include_untracked=False,
        )
    )
    if changed is None:
        return None
    return [path for path in changed if _is_relevant_changed_path(path)]


def _build_shared_extras(extras_by_package: Dict[str, List[str]]) -> Dict[str, List[str]]:
    extras_to_packages: Dict[str, List[str]] = {}
    for package, extras in extras_by_package.items():
        for extra in extras:
            extras_to_packages.setdefault(extra, []).append(package)
    shared: Dict[str, List[str]] = {}
    for extra, packages in extras_to_packages.items():
        if len(packages) > 1:
            shared[extra] = sorted(packages)
    return shared


def _format_list(values: List[str]) -> str:
    return ', '.join(values) if values else 'none'


def _format_shared_table(shared: Dict[str, List[str]]) -> List[str]:
    lines = ['| Extra | Packages | Notes |', '| --- | --- | --- |']
    if not shared:
        lines.append('| none | none | none |')
        return lines
    missing = [extra for extra in sorted(shared.keys()) if extra not in EXTRA_NOTES]
    if missing:
        missing_list = ', '.join(missing)
        raise SystemExit(f'Missing notes for shared extras: {missing_list}')
    for extra in sorted(shared.keys()):
        packages = ', '.join(shared[extra])
        note = EXTRA_NOTES[extra]
        lines.append(f'| {extra} | {packages} | {note} |')
    return lines


def _format_package_table(
    extras_by_package: Dict[str, List[str]], shared_extras: List[str]
) -> List[str]:
    shared_set = set(shared_extras)
    lines = ['| Package | Shared extras | Unique extras |', '| --- | --- | --- |']
    for package in sorted(extras_by_package.keys()):
        extras = extras_by_package[package]
        shared = [extra for extra in extras if extra in shared_set]
        unique = [extra for extra in extras if extra not in shared_set]
        lines.append(f'| {package} | {_format_list(shared)} | {_format_list(unique)} |')
    return lines


def _format_owned_table_block(
    *,
    path: Path,
    config_dir: Optional[Path],
    table_lines: List[str],
) -> List[str]:
    block = '\n'.join(table_lines) + '\n'
    formatted = format_strict_markdown(path, block, config_dir=config_dir).splitlines()
    return ['', *formatted, '']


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


def _sync_doc(root: Path, check: bool) -> int:
    doc_path = (root / DOC_PATH).resolve()
    config_dir = resolve_mdformat_config_dir(root)
    content, lines = read_text_lines(doc_path, encoding='utf-8')

    extras_by_package = _collect_extras(root)
    shared = _build_shared_extras(extras_by_package)
    shared_table = _format_owned_table_block(
        path=doc_path,
        config_dir=config_dir,
        table_lines=_format_shared_table(shared),
    )
    per_package_table = _format_owned_table_block(
        path=doc_path,
        config_dir=config_dir,
        table_lines=_format_package_table(extras_by_package, sorted(shared.keys())),
    )

    updated_lines = _replace_block(lines, SHARED_START, SHARED_END, shared_table)
    updated_lines = _replace_block(
        updated_lines, PER_PACKAGE_START, PER_PACKAGE_END, per_package_table
    )

    updated = '\n'.join(updated_lines)
    if content.endswith('\n'):
        updated += '\n'

    if updated == content:
        emit_line(f'{doc_path} is up to date.')
        return 0

    if check:
        emit_line(f'{doc_path} is out of date.', file=sys.stderr)
        return 1

    write_text_path(doc_path, updated, encoding='utf-8', newline='\n')
    emit_line(f'Updated {doc_path}')
    return 0


def _run(args: object) -> int:
    root = repo_root()
    if bool(getattr(args, 'changed_only', False)):
        relevant = _resolve_relevant_changed_paths(
            root,
            base=getattr(args, 'base', None),
            head=getattr(args, 'head', None),
            paths=getattr(args, 'paths', []),
        )
        if relevant is None:
            emit_line(
                'Unable to resolve git changed files; running full package metadata policy sync.'
            )
        elif not relevant:
            emit_line('No package metadata policy inputs changed; skipping.')
            return 0
    return _sync_doc(root, bool(getattr(args, 'check', False)))


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
