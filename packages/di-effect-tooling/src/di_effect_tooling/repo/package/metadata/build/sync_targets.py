#!/usr/bin/env python
"""Sync Hatch build targets in package pyproject.toml files."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.text import find_section
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import build_check_command
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args  # noqa: F401
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.package.metadata.build.policy import PackageBuildTargetsPolicy
from di_effect_tooling.repo.package.metadata.build.policy import load_package_build_targets_policy
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SECTION_WHEEL = 'tool.hatch.build.targets.wheel'
SECTION_WHEEL_FORCE_INCLUDE = 'tool.hatch.build.targets.wheel.force-include'
SECTION_SDIST_FORCE_INCLUDE = 'tool.hatch.build.targets.sdist.force-include'
MANAGED_SECTIONS = (
    SECTION_WHEEL,
    SECTION_WHEEL_FORCE_INCLUDE,
    SECTION_SDIST_FORCE_INCLUDE,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _render_force_include_block(
    section: str,
    *,
    force_include: Sequence[Tuple[str, str]],
) -> List[str]:
    lines = [f'[{section}]']
    for source, target in force_include:
        lines.append(f'"{source}" = "{target}"')
    return lines


def _render_target_blocks(
    module: str,
    *,
    policy: Optional[PackageBuildTargetsPolicy] = None,
) -> List[str]:
    build_targets_policy = policy or load_package_build_targets_policy()
    return [
        f'[{SECTION_WHEEL}]',
        f'include = ["{build_targets_policy.expected_include_prefix}{module}"]',
        f'sources = {json.dumps(list(build_targets_policy.expected_sources), ensure_ascii=True)}',
        '',
        *_render_force_include_block(
            SECTION_WHEEL_FORCE_INCLUDE,
            force_include=build_targets_policy.expected_force_include,
        ),
        '',
        *_render_force_include_block(
            SECTION_SDIST_FORCE_INCLUDE,
            force_include=build_targets_policy.expected_force_include,
        ),
    ]


def _replace_or_append_sections(lines: List[str], block: List[str]) -> List[str]:
    ranges = []
    for section in MANAGED_SECTIONS:
        start, end = find_section(lines, section)
        if start != -1:
            ranges.append((start, end))
    if not ranges:
        if lines and lines[-1].strip():
            lines.append('')
        return lines + block
    start = min(section_start for section_start, _section_end in ranges)
    end = max(section_end for _section_start, section_end in ranges)
    return lines[:start] + block + lines[end:]


def _sync_targets(root: Path, check: bool) -> int:
    touched: List[Path] = []
    build_targets_policy = load_package_build_targets_policy()
    for package in collect_package_records_or_raise(root=root):
        content, lines = read_text_lines(package.pyproject_path, encoding='utf-8')
        updated_lines = _replace_or_append_sections(
            lines,
            _render_target_blocks(package.module_name, policy=build_targets_policy),
        )
        updated = '\n'.join(updated_lines)
        if content.endswith('\n'):
            updated += '\n'
        if updated != content:
            if not check:
                write_text_path(package.pyproject_path, updated, encoding='utf-8', newline='\n')
            touched.append(package.pyproject_path)

    if touched and check:
        emit_line('Package build targets out of sync:')
        for path in touched:
            emit_line(f'- {format_path(path, root)}')
        return 1
    if touched:
        for path in touched:
            emit_line(f'Updated {format_path(path, root)}')
    else:
        emit_line('Package build targets already in sync.')
    return 0


def _run(args) -> int:
    root = repo_root()
    return _sync_targets(root, args.check)


# ============================================================================
# Module State
# ============================================================================

app, run = build_check_command(
    app_help='Sync Hatch wheel build targets across packages.',
    runner=_run,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
