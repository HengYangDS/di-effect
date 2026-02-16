#!/usr/bin/env python
"""Sync package metadata fields from di-effect-core across packages."""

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
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Sync package metadata fields from di-effect-core.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc


CANONICAL_PACKAGE = 'di-effect-core'
SECTION_BUILD = 'build-system'
SECTION_PROJECT = 'project'
BUILD_KEYS = ('requires', 'build-backend')
PROJECT_KEYS = ('version', 'requires-python', 'license', 'readme', 'authors')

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


def load_pyproject(path: Path) -> Dict[str, object]:
    content = path.read_text(encoding='utf-8-sig')
    return tomllib.loads(content)


def iter_package_pyprojects(root: Path) -> Iterable[Tuple[str, Path]]:
    packages_dir = root / 'packages'
    for pyproject in sorted(packages_dir.glob('*/pyproject.toml')):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str) and name:
            yield name, pyproject


def read_text(path: Path) -> str:
    return path.read_text(encoding='utf-8-sig')


def write_text(path: Path, content: str) -> None:
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def find_section(lines: List[str], section: str) -> Tuple[int, int]:
    start = None
    for idx, line in enumerate(lines):
        if line.strip() == f'[{section}]':
            start = idx
            break
    if start is None:
        raise ValueError(f'Section [{section}] not found')
    end = len(lines)
    for idx in range(start + 1, len(lines)):
        if lines[idx].startswith('['):
            end = idx
            break
    return start, end


def find_block_range(lines: List[str], section: str, key: str) -> Tuple[int, int]:
    start, end = find_section(lines, section)
    key_idx = None
    for idx in range(start + 1, end):
        if lines[idx].lstrip().startswith(f'{key} ='):
            key_idx = idx
            break
    if key_idx is None:
        raise ValueError(f'Key {key!r} not found in section [{section}]')
    line = lines[key_idx]
    if '[' in line and ']' not in line:
        for idx in range(key_idx + 1, end):
            if ']' in lines[idx]:
                return key_idx, idx
        raise ValueError(f'List for key {key!r} not closed in section [{section}]')
    return key_idx, key_idx


def extract_blocks(lines: List[str], section: str, keys: Tuple[str, ...]) -> Dict[str, List[str]]:
    blocks: Dict[str, List[str]] = {}
    for key in keys:
        start, end = find_block_range(lines, section, key)
        blocks[key] = lines[start : end + 1]
    return blocks


def apply_blocks(
    lines: List[str],
    section: str,
    blocks: Dict[str, List[str]],
) -> None:
    for key, block in blocks.items():
        start, end = find_block_range(lines, section, key)
        lines[start : end + 1] = block


def format_path(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _load_canonical_blocks(path: Path) -> Dict[str, List[str]]:
    canonical_lines = read_text(path).splitlines()
    return {
        SECTION_BUILD: extract_blocks(canonical_lines, SECTION_BUILD, BUILD_KEYS),
        SECTION_PROJECT: extract_blocks(canonical_lines, SECTION_PROJECT, PROJECT_KEYS),
    }


def _sync_package(
    path: Path,
    *,
    canonical_blocks: Dict[str, List[str]],
    check: bool,
) -> bool:
    content = read_text(path)
    lines = content.splitlines()
    apply_blocks(lines, SECTION_BUILD, canonical_blocks[SECTION_BUILD])
    apply_blocks(lines, SECTION_PROJECT, canonical_blocks[SECTION_PROJECT])
    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'
    if updated == content:
        return False
    if not check:
        write_text(path, updated)
    return True


def _report_sync(touched: List[Path], root: Path, check: bool) -> int:
    if touched and check:
        print('Package metadata out of sync:')
        for path in touched:
            print(f'- {format_path(path, root)}')
        return 1
    if touched:
        for path in touched:
            print(f'Updated {format_path(path, root)}')
    else:
        print('Package metadata already in sync.')
    return 0


def sync_packages(root: Path, check: bool) -> int:
    packages = dict(iter_package_pyprojects(root))
    canonical_path = packages.get(CANONICAL_PACKAGE)
    if canonical_path is None:
        raise SystemExit(f'Canonical package {CANONICAL_PACKAGE!r} not found.')

    canonical_blocks = _load_canonical_blocks(canonical_path)

    touched: List[Path] = []
    for name, path in sorted(packages.items()):
        if name == CANONICAL_PACKAGE:
            continue
        if _sync_package(path, canonical_blocks=canonical_blocks, check=check):
            touched.append(path)

    return _report_sync(touched, root, check)


def _run(args) -> int:
    root = repo_root()
    return sync_packages(root, args.check)


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
