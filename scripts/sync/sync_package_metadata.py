#!/usr/bin/env python
"""Sync package metadata fields from the canonical package across packages."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.text.sections import require_section
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.package_metadata_runtime import collect_package_records_or_raise
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.package_metadata_policy import PACKAGE_METADATA_CANONICAL_PACKAGE
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


CANONICAL_PACKAGE = PACKAGE_METADATA_CANONICAL_PACKAGE
SECTION_BUILD = 'build-system'
SECTION_PROJECT = 'project'
BUILD_KEYS = ('requires', 'build-backend')
PROJECT_KEYS = ('version', 'requires-python', 'license', 'readme', 'authors')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync package metadata fields from the canonical package.',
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
    """Run the command."""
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


def _find_block_range(lines: List[str], section: str, key: str) -> Tuple[int, int]:
    """Find block range."""
    start, end = require_section(lines, section)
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


def _extract_blocks(lines: List[str], section: str, keys: Tuple[str, ...]) -> Dict[str, List[str]]:
    """Extract blocks."""
    blocks: Dict[str, List[str]] = {}
    for key in keys:
        start, end = _find_block_range(lines, section, key)
        blocks[key] = lines[start : end + 1]
    return blocks


def _apply_blocks(
    lines: List[str],
    section: str,
    blocks: Dict[str, List[str]],
) -> None:
    """Apply blocks."""
    for key, block in blocks.items():
        start, end = _find_block_range(lines, section, key)
        lines[start : end + 1] = block


def _load_canonical_blocks(path: Path) -> Dict[str, List[str]]:
    """Load canonical blocks."""
    canonical_lines = read_lines(path, encoding='utf-8')
    return {
        SECTION_BUILD: _extract_blocks(canonical_lines, SECTION_BUILD, BUILD_KEYS),
        SECTION_PROJECT: _extract_blocks(canonical_lines, SECTION_PROJECT, PROJECT_KEYS),
    }


def _sync_package(
    path: Path,
    *,
    canonical_blocks: Dict[str, List[str]],
    check: bool,
) -> bool:
    """Return sync package."""
    content, lines = read_text_lines(path, encoding='utf-8')
    _apply_blocks(lines, SECTION_BUILD, canonical_blocks[SECTION_BUILD])
    _apply_blocks(lines, SECTION_PROJECT, canonical_blocks[SECTION_PROJECT])
    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'
    if updated == content:
        return False
    if not check:
        write_text(path, updated, encoding='utf-8', newline='\n')
    return True


def _report_sync(touched: List[Path], root: Path, check: bool) -> int:
    """Return report sync."""
    if touched and check:
        emit_line('Package metadata out of sync:')
        for path in touched:
            emit_line(f'- {format_path(path, root)}')
        return 1
    if touched:
        for path in touched:
            emit_line(f'Updated {format_path(path, root)}')
    else:
        emit_line('Package metadata already in sync.')
    return 0


def _sync_packages(root: Path, check: bool) -> int:
    """Sync packages."""
    package_records = collect_package_records_or_raise(root=root)
    packages_by_name = {package.name: package for package in package_records}
    canonical_package = packages_by_name.get(CANONICAL_PACKAGE)
    if canonical_package is None:
        raise SystemExit(f'Canonical package {CANONICAL_PACKAGE!r} not found.')

    canonical_blocks = _load_canonical_blocks(canonical_package.pyproject_path)

    touched: List[Path] = []
    for package in sorted(package_records, key=lambda item: item.name):
        if package.name == CANONICAL_PACKAGE:
            continue
        if _sync_package(package.pyproject_path, canonical_blocks=canonical_blocks, check=check):
            touched.append(package.pyproject_path)

    return _report_sync(touched, root, check)


def _run(args) -> int:
    """Run."""
    root = repo_root()
    return _sync_packages(root, args.check)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
