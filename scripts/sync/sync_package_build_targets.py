#!/usr/bin/env python
"""Sync Hatch build targets in package pyproject.toml files."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.text.sections import find_section
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.package_build_targets_policy import (
    PACKAGE_BUILD_TARGETS_EXPECTED_FORCE_INCLUDE,
)
from di_effect_tooling.repo.package_build_targets_policy import (
    PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX,
)
from di_effect_tooling.repo.package_build_targets_policy import (
    PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES,
)
from di_effect_tooling.repo.packages import iter_package_pyprojects
from di_effect_tooling.repo.packages import package_module_name
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


SECTION_WHEEL = 'tool.hatch.build.targets.wheel'
SECTION_WHEEL_FORCE_INCLUDE = 'tool.hatch.build.targets.wheel.force-include'
SECTION_SDIST_FORCE_INCLUDE = 'tool.hatch.build.targets.sdist.force-include'
MANAGED_SECTIONS = (
    SECTION_WHEEL,
    SECTION_WHEEL_FORCE_INCLUDE,
    SECTION_SDIST_FORCE_INCLUDE,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync Hatch wheel build targets across packages.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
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


# ============================================================================
# Helpers
# ============================================================================


def _iter_package_pyprojects_with_names(root: Path) -> Iterable[Tuple[str, Path]]:
    """Iterate package pyprojects with names."""
    for pyproject in iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str) and name:
            yield name, pyproject


def _render_force_include_block(section: str) -> List[str]:
    """Render a force-include block."""
    lines = [f'[{section}]']
    for source, target in PACKAGE_BUILD_TARGETS_EXPECTED_FORCE_INCLUDE:
        lines.append(f'"{source}" = "{target}"')
    return lines


def _render_target_blocks(module: str) -> List[str]:
    """Render managed Hatch build target blocks."""
    return [
        f'[{SECTION_WHEEL}]',
        f'include = ["{PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX}{module}"]',
        f'sources = {json.dumps(list(PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES), ensure_ascii=True)}',
        '',
        *_render_force_include_block(SECTION_WHEEL_FORCE_INCLUDE),
        '',
        *_render_force_include_block(SECTION_SDIST_FORCE_INCLUDE),
    ]


def _replace_or_append_sections(lines: List[str], block: List[str]) -> List[str]:
    """Replace or append managed sections."""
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
    """Sync targets."""
    touched: List[Path] = []
    for name, path in _iter_package_pyprojects_with_names(root):
        module = package_module_name(name)
        content = read_text(path, encoding='utf-8-sig')
        lines = content.splitlines()
        updated_lines = _replace_or_append_sections(lines, _render_target_blocks(module))
        updated = '\n'.join(updated_lines)
        if content.endswith('\n'):
            updated += '\n'
        if updated != content:
            if not check:
                write_text(path, updated, encoding='utf-8', newline='\n')
            touched.append(path)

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
    """Run."""
    root = repo_root()
    return _sync_targets(root, args.check)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
