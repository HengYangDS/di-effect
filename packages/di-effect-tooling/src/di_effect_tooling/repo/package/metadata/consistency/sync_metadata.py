#!/usr/bin/env python
"""Sync package metadata fields from the canonical package across packages."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.text import require_section
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import build_check_command
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args  # noqa: F401
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.package.policy.topology.loading import load_package_topology_policy
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SECTION_BUILD = 'build-system'
SECTION_PROJECT = 'project'
BUILD_KEYS = ('requires', 'build-backend')
PROJECT_KEYS = ('version', 'requires-python', 'license', 'readme', 'authors')
_BlockMap = Dict[str, List[str]]
_SectionBlockMap = Dict[str, _BlockMap]

# ============================================================================
# Private Helpers
# ============================================================================


def _find_block_range(lines: List[str], section: str, key: str) -> Tuple[int, int]:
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


def _extract_blocks(lines: List[str], section: str, keys: Tuple[str, ...]) -> _BlockMap:
    blocks: _BlockMap = {}
    for key in keys:
        start, end = _find_block_range(lines, section, key)
        blocks[key] = lines[start : end + 1]
    return blocks


def _apply_blocks(
    lines: List[str],
    section: str,
    blocks: _BlockMap,
) -> None:
    for key, block in blocks.items():
        start, end = _find_block_range(lines, section, key)
        lines[start : end + 1] = block


def _load_canonical_blocks(path: Path) -> _SectionBlockMap:
    canonical_lines = read_lines(path, encoding='utf-8')
    return {
        SECTION_BUILD: _extract_blocks(canonical_lines, SECTION_BUILD, BUILD_KEYS),
        SECTION_PROJECT: _extract_blocks(canonical_lines, SECTION_PROJECT, PROJECT_KEYS),
    }


def _sync_package(
    path: Path,
    *,
    canonical_blocks: _SectionBlockMap,
    check: bool,
) -> bool:
    content, lines = read_text_lines(path, encoding='utf-8')
    _apply_blocks(lines, SECTION_BUILD, canonical_blocks[SECTION_BUILD])
    _apply_blocks(lines, SECTION_PROJECT, canonical_blocks[SECTION_PROJECT])
    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'
    if updated == content:
        return False
    if not check:
        write_text_path(path, updated, encoding='utf-8', newline='\n')
    return True


def _report_sync(touched: List[Path], root: Path, check: bool) -> int:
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


def _canonical_package_name() -> str:
    return load_package_topology_policy().canonical_package


def _sync_packages(root: Path, check: bool) -> int:
    package_records = collect_package_records_or_raise(root=root)
    packages_by_name = {package.name: package for package in package_records}
    canonical_package_name = _canonical_package_name()
    canonical_package = packages_by_name.get(canonical_package_name)
    if canonical_package is None:
        raise SystemExit(f'Canonical package {canonical_package_name!r} not found.')

    canonical_blocks = _load_canonical_blocks(canonical_package.pyproject_path)

    touched: List[Path] = []
    for package in sorted(package_records, key=lambda item: item.name):
        if package.name == canonical_package_name:
            continue
        if _sync_package(package.pyproject_path, canonical_blocks=canonical_blocks, check=check):
            touched.append(package.pyproject_path)

    return _report_sync(touched, root, check)


def _run(args: object) -> int:
    root = repo_root()
    return _sync_packages(root, bool(getattr(args, 'check', False)))


# ============================================================================
# Module State
# ============================================================================

app, run = build_check_command(
    app_help='Sync package metadata fields from the canonical package.',
    runner=_run,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
