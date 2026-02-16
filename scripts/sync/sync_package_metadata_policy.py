#!/usr/bin/env python
"""Sync package metadata policy extras tables from packages/*/pyproject.toml."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Sync package metadata policy extras tables.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


try:
    import tomllib
except ImportError:  # pragma: no cover - fallback for Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc


DOC_PATH = Path('docs/ssot/guides/reference/07_PACKAGE_METADATA_POLICY.md')
SHARED_START = '<!-- extras-shared:start -->'
SHARED_END = '<!-- extras-shared:end -->'
PER_PACKAGE_START = '<!-- extras-per-package:start -->'
PER_PACKAGE_END = '<!-- extras-per-package:end -->'

EXTRA_NOTES = {
    'kafka': 'Streaming clients and adapters.',
    'logging': 'Structured logging helpers.',
    'mcp': 'MCP adapters.',
    'orjson': 'Fast JSON serialization.',
    'pandas': 'Dataframe adapters.',
    'postgres': 'Postgres connectors.',
    'redis': 'Redis protocol connectors and caching (Dragonfly compatible).',
}

# ============================================================================
# Helpers
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(check=check)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


def read_text(path: Path) -> str:
    return path.read_text(encoding='utf-8-sig')


def write_text(path: Path, content: str) -> None:
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def load_pyproject(path: Path) -> Dict[str, object]:
    try:
        return tomllib.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, TypeError, ValueError) as exc:  # pragma: no cover - configuration errors
        raise ValueError(f'Failed to parse {path}: {exc}') from exc


def iter_package_pyprojects(root: Path) -> Iterable[Path]:
    packages_dir = root / 'packages'
    yield from sorted(packages_dir.glob('*/pyproject.toml'))


def extract_project_name(pyproject: Dict[str, object], source: Path) -> str:
    project = pyproject.get('project')
    if isinstance(project, dict):
        name = project.get('name')
        if isinstance(name, str) and name:
            return name
    return source.parent.name


def extract_extras(pyproject: Dict[str, object], source: Path) -> List[str]:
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


def collect_extras(root: Path) -> Dict[str, List[str]]:
    extras_by_package: Dict[str, List[str]] = {}
    for pyproject_path in iter_package_pyprojects(root):
        data = load_pyproject(pyproject_path)
        package_name = extract_project_name(data, pyproject_path)
        extras_by_package[package_name] = extract_extras(data, pyproject_path)
    return extras_by_package


def build_shared_extras(extras_by_package: Dict[str, List[str]]) -> Dict[str, List[str]]:
    extras_to_packages: Dict[str, List[str]] = {}
    for package, extras in extras_by_package.items():
        for extra in extras:
            extras_to_packages.setdefault(extra, []).append(package)
    shared: Dict[str, List[str]] = {}
    for extra, packages in extras_to_packages.items():
        if len(packages) > 1:
            shared[extra] = sorted(packages)
    return shared


def format_list(values: List[str]) -> str:
    return ', '.join(values) if values else 'none'


def format_shared_table(shared: Dict[str, List[str]]) -> List[str]:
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


def format_package_table(
    extras_by_package: Dict[str, List[str]], shared_extras: List[str]
) -> List[str]:
    shared_set = set(shared_extras)
    lines = ['| Package | Shared extras | Unique extras |', '| --- | --- | --- |']
    for package in sorted(extras_by_package.keys()):
        extras = extras_by_package[package]
        shared = [extra for extra in extras if extra in shared_set]
        unique = [extra for extra in extras if extra not in shared_set]
        lines.append(f'| {package} | {format_list(shared)} | {format_list(unique)} |')
    return lines


def replace_block(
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


def sync_doc(root: Path, check: bool) -> int:
    doc_path = (root / DOC_PATH).resolve()
    content = read_text(doc_path)
    lines = content.splitlines()

    extras_by_package = collect_extras(root)
    shared = build_shared_extras(extras_by_package)
    shared_table = format_shared_table(shared)
    per_package_table = format_package_table(extras_by_package, sorted(shared.keys()))

    updated_lines = replace_block(lines, SHARED_START, SHARED_END, shared_table)
    updated_lines = replace_block(
        updated_lines, PER_PACKAGE_START, PER_PACKAGE_END, per_package_table
    )

    updated = '\n'.join(updated_lines)
    if content.endswith('\n'):
        updated += '\n'

    if check:
        if updated != content:
            print(f'{doc_path} is out of date.', file=sys.stderr)
            return 1
        print(f'{doc_path} is up to date.')
        return 0

    if updated != content:
        write_text(doc_path, updated)
        print(f'Updated {doc_path}')
    else:
        print(f'No changes needed for {doc_path}')
    return 0


def _run(args) -> int:
    root = repo_root()
    return sync_doc(root, args.check)


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
