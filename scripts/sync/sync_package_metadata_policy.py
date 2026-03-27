#!/usr/bin/env python
"""Sync package metadata policy extras tables from package pyprojects."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import iter_package_pyprojects as _iter_package_pyprojects
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


DOC_PATH = Path('docs/guides/reference/package-metadata-policy.md')
SHARED_START = '<!-- extras-shared:start -->'
SHARED_END = '<!-- extras-shared:end -->'
PER_PACKAGE_START = '<!-- extras-per-package:start -->'
PER_PACKAGE_END = '<!-- extras-per-package:end -->'

EXTRA_NOTES = {
    'kafka': 'Streaming clients and adapters.',
    'logging': 'Structured logging helpers.',
    'mcp': 'MCP adapters.',
    'orjson': 'Fast JSON serialization.',
    'pydantic': 'Pydantic validation helpers.',
    'pandas': 'Dataframe adapters.',
    'postgres': 'Postgres connectors.',
    'redis': 'Redis protocol connectors and caching (Dragonfly compatible).',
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
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    changed_only: bool = typer.Option(
        False,
        '--changed-only',
        help='Limit check to changed package metadata/doc inputs.',
    ),
    base: Optional[str] = typer.Option(None, '--base', help='Base git ref for changed-only mode.'),
    head: Optional[str] = typer.Option(None, '--head', help='Head git ref for changed-only mode.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync package metadata policy tables."""
    args = SimpleNamespace(
        check=check,
        changed_only=changed_only,
        base=base,
        head=head,
        paths=list(paths or []),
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


def _extract_project_name(pyproject: Dict[str, object], source: Path) -> str:
    """Extract the project name from a pyproject."""
    project = pyproject.get('project')
    if isinstance(project, dict):
        name = project.get('name')
        if isinstance(name, str) and name:
            return name
    return source.parent.name


def _extract_extras(pyproject: Dict[str, object], source: Path) -> List[str]:
    """Extract optional extras from a pyproject."""
    project = pyproject.get('project')
    if project is None:
        return []
    if not isinstance(project, dict):
        raise TypeError(f'Invalid project table in {source}')
    optional_deps = project.get('optional-dependencies') or {}
    if not isinstance(optional_deps, dict):
        raise TypeError(f'Invalid optional-dependencies in {source}')
    extras = [key for key in optional_deps if key != 'all']
    return sorted(extras)


def _collect_extras(root: Path) -> Dict[str, List[str]]:
    """Collect extras for each package."""
    extras_by_package: Dict[str, List[str]] = {}
    for pyproject_path in _iter_package_pyprojects(root):
        data = load_pyproject(pyproject_path)
        package_name = _extract_project_name(data, pyproject_path)
        extras_by_package[package_name] = _extract_extras(data, pyproject_path)
    return extras_by_package


def _is_relevant_changed_path(rel_path: str) -> bool:
    """Return whether changed path can affect metadata policy tables."""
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
    """Resolve relevant changed paths or return None when git scope is unavailable."""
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
    """Build a map of shared extras to packages."""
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
    """Format a list for markdown table cells."""
    return ', '.join(values) if values else 'none'


def _format_shared_table(shared: Dict[str, List[str]]) -> List[str]:
    """Format the shared extras markdown table."""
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
    """Format the per-package extras markdown table."""
    shared_set = set(shared_extras)
    lines = ['| Package | Shared extras | Unique extras |', '| --- | --- | --- |']
    for package in sorted(extras_by_package.keys()):
        extras = extras_by_package[package]
        shared = [extra for extra in extras if extra in shared_set]
        unique = [extra for extra in extras if extra not in shared_set]
        lines.append(f'| {package} | {_format_list(shared)} | {_format_list(unique)} |')
    return lines


def _replace_block(
    lines: List[str], start_marker: str, end_marker: str, block_lines: List[str]
) -> List[str]:
    """Replace a marker-delimited block with new lines."""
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
    """Sync the policy doc content with current extras."""
    doc_path = (root / DOC_PATH).resolve()
    config_dir = resolve_mdformat_config_dir(root)
    content = read_text(doc_path, encoding='utf-8-sig')
    lines = content.splitlines()

    extras_by_package = _collect_extras(root)
    shared = _build_shared_extras(extras_by_package)
    shared_table = _format_shared_table(shared)
    per_package_table = _format_package_table(extras_by_package, sorted(shared.keys()))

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
    """Execute the sync workflow."""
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
    return _sync_doc(root, args.check)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
