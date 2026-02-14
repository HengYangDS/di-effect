#!/usr/bin/env python
"""Update design-doc line counts in docs/ssot README and core status."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

# ============================================================================
# Main
# ============================================================================


PIPE = '\u2502'
BRANCH = '\u251c\u2500\u2500'
END = '\u2514\u2500\u2500'


app = typer.Typer(
    help='Update design-doc line counts in docs/ssot README and core status.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(
        False,
        '--check',
        help='Do not write files; exit 1 if updates are required.',
    ),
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


def read_text_strip_bom(path: Path) -> str:
    return path.read_text(encoding='utf-8-sig')


def write_text_utf8_lf(path: Path, content: str) -> None:
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def line_count(path: Path) -> int:
    with path.open('r', encoding='utf-8', errors='replace') as handle:
        return sum(1 for _ in handle)


def sum_lines(paths: Iterable[Path]) -> int:
    total = 0
    for path in paths:
        total += line_count(path)
    return total


def replace_first_line_marker(line: str, marker: str, new_count: int) -> str:
    match = re.search(r'(\d+)(?=\s*' + re.escape(marker) + r')', line)
    if not match:
        return line
    start, end = match.span(1)
    return line[:start] + str(new_count) + line[end:]


def update_table_line_count(line: str, new_count: object, column_index: int = 1) -> str:
    parts = [part.strip() for part in line.strip().strip('|').split('|')]
    if len(parts) <= column_index:
        return line
    parts[column_index] = str(new_count)
    return '| ' + ' | '.join(parts) + ' |'


def update_readme(  # noqa: C901, PLR0912, PLR0915
    readme_path: Path,
    counts: Dict[str, Dict[str, int]],
    write: bool,
) -> bool:
    if not readme_path.exists():
        return False
    content = read_text_strip_bom(readme_path)
    lines = content.splitlines()

    core_counts = counts['core']
    guide_counts = counts['guides']
    totals = counts['totals']

    # Pass 1: update tree block using section context.
    section = None
    core_stack = []
    guide_stack = []
    for idx, line in enumerate(lines):
        if f'{BRANCH} core/' in line:
            section = 'core'
            core_stack = []
        elif f'{BRANCH} guides/' in line:
            section = 'guides'
        elif f'{BRANCH} adr/' in line:
            section = 'adr'
        elif f'{BRANCH} planning/' in line:
            section = 'planning'
        elif f'{END} archives/' in line or f'{BRANCH} archives/' in line:
            section = 'archives'

        if section == 'guides' and f'{BRANCH} guides/' in line:
            guide_stack = []

        if line.lstrip().startswith(f'{PIPE} {BRANCH}') or line.lstrip().startswith(
            f'{PIPE} {END}'
        ):
            match = re.search(r'\u2500\u2500\s+([^\s]+\.md)', line)
            if match and section == 'planning' and match.group(1) == 'README.md':
                lines[idx] = replace_first_line_marker(
                    line, 'lines', totals['planning_readme_lines']
                )
        if section == 'core':
            tree_match = re.search(
                r'^(?P<prefix>(?:\s*\u2502\s*)*)(?:\u251c\u2500\u2500|\u2514\u2500\u2500)\s+(?P<token>[^\s]+)',
                line,
            )
            if tree_match:
                prefix = tree_match.group('prefix')
                token = tree_match.group('token')
                pipe_count = prefix.count(PIPE)
                rel_depth = max(0, pipe_count - 1)
                if token == 'core/':
                    core_stack = []
                elif token.endswith('/'):
                    core_stack = core_stack[:rel_depth]
                    core_stack.append(token.rstrip('/'))
                elif token.endswith('.md'):
                    core_stack = core_stack[:rel_depth]
                    rel_path = '/'.join([*core_stack, token]) if core_stack else token
                    if rel_path in core_counts:
                        lines[idx] = replace_first_line_marker(line, 'lines', core_counts[rel_path])
        if section == 'guides':
            tree_match = re.search(
                r'^(?P<prefix>(?:\s*\u2502\s*)*)(?:\u251c\u2500\u2500|\u2514\u2500\u2500)\s+(?P<token>[^\s]+)',
                line,
            )
            if tree_match:
                prefix = tree_match.group('prefix')
                token = tree_match.group('token')
                pipe_count = prefix.count(PIPE)
                rel_depth = max(0, pipe_count - 1)
                if token == 'guides/':
                    guide_stack = []
                elif token.endswith('/'):
                    guide_stack = guide_stack[:rel_depth]
                    guide_stack.append(token.rstrip('/'))
                elif token.endswith('.md'):
                    guide_stack = guide_stack[:rel_depth]
                    rel_path = '/'.join([*guide_stack, token]) if guide_stack else token
                    if rel_path in guide_counts:
                        lines[idx] = replace_first_line_marker(
                            line, 'lines', guide_counts[rel_path]
                        )

    # Pass 2: update line counts near explicit file references.
    for idx, line in enumerate(lines):
        for rel_path, count in core_counts.items():
            token = f'core/{rel_path}'
            if token in line:
                lines[idx] = replace_first_line_marker(lines[idx], 'lines', count)
        for filename, count in guide_counts.items():
            token = f'guides/{filename}'
            if token in line:
                lines[idx] = replace_first_line_marker(lines[idx], 'lines', count)

    # Pass 3: update stats table rows.
    for idx, line in enumerate(lines):
        if line.startswith('| Core design (core/)'):
            lines[idx] = update_table_line_count(line, totals['core_files'], column_index=1)
            lines[idx] = update_table_line_count(lines[idx], totals['core_lines'], column_index=2)
        elif line.startswith('| ADR (adr/)'):
            lines[idx] = update_table_line_count(line, totals['adr_files'], column_index=1)
            lines[idx] = update_table_line_count(lines[idx], totals['adr_lines'], column_index=2)
        elif line.startswith('| Developer guides (guides/)'):
            lines[idx] = update_table_line_count(line, totals['guides_files'], column_index=1)
            lines[idx] = update_table_line_count(lines[idx], totals['guides_lines'], column_index=2)
        elif line.startswith('| Planning docs (planning/)'):
            lines[idx] = update_table_line_count(line, totals['planning_files'], column_index=1)
            lines[idx] = update_table_line_count(
                lines[idx], totals['planning_lines'], column_index=2
            )
        elif line.startswith('| **Active docs total**'):
            lines[idx] = update_table_line_count(
                line, f'**{totals["active_files"]}**', column_index=1
            )
            lines[idx] = update_table_line_count(
                lines[idx], f'**{totals["active_lines"]}**', column_index=2
            )

    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'
    changed = updated != content
    if changed and write:
        write_text_utf8_lf(readme_path, updated)
    return changed


def update_project_status(  # noqa: C901
    status_path: Path, counts: Dict[str, Dict[str, int]], write: bool
) -> bool:
    if not status_path.exists():
        return False
    content = read_text_strip_bom(status_path)
    lines = content.splitlines()

    core_counts = counts['core']
    core_counts_by_name = {Path(name).name: count for name, count in core_counts.items()}
    totals = counts['totals']

    row_counts: Dict[str, Optional[int]] = {
        '01_QUICK_START.md': core_counts_by_name.get('01_QUICK_START.md'),
        '02_EXAMPLES_FAQ.md': core_counts_by_name.get('02_EXAMPLES_FAQ.md'),
        '01_01+01_02': totals['series_01'],
        '02_01+02_02': totals['series_02'],
        '03_01+03_02+03_03': totals['series_03_abc'],
        '03_04+03_05': totals['series_03_de'],
        '04_01+04_02': totals['series_04'],
        '01_IMPLEMENTATION_GUIDE.md': core_counts_by_name.get('01_IMPLEMENTATION_GUIDE.md'),
        'adr/README.md': totals['adr_readme_lines'],
        'planning/README.md': totals['planning_readme_lines'],
    }

    for idx, line in enumerate(lines):
        if line.startswith('| [../00/01_QUICK_START.md]'):
            lines[idx] = update_table_line_count(
                line, row_counts['01_QUICK_START.md'], column_index=1
            )
        elif line.startswith('| [../00/02_EXAMPLES_FAQ.md]'):
            lines[idx] = update_table_line_count(
                line, row_counts['02_EXAMPLES_FAQ.md'], column_index=1
            )
        elif '[01_LAYERS_DSL.md' in line and '[02_CONCURRENCY_GRAPH.md' in line:
            lines[idx] = update_table_line_count(line, row_counts['01_01+01_02'], column_index=1)
        elif '[01_CORE_TYPES_SPEC.md' in line and '[02_ADVANCED_TYPES.md' in line:
            lines[idx] = update_table_line_count(line, row_counts['02_01+02_02'], column_index=1)
        elif '[01_CORE_TYPES_IMPLEMENTATION.md' in line and '[02_DI_SYSTEM.md' in line:
            lines[idx] = update_table_line_count(
                line, row_counts['03_01+03_02+03_03'], column_index=1
            )
        elif '[04_HOOKS_PLUGINS.md' in line and '[05_TESTING.md' in line:
            lines[idx] = update_table_line_count(line, row_counts['03_04+03_05'], column_index=1)
        elif '[01_COMPILATION_CACHE.md' in line and '[02_LIFECYCLE_DIAGNOSTICS.md' in line:
            lines[idx] = update_table_line_count(line, row_counts['04_01+04_02'], column_index=1)
        elif line.startswith('| [../05/01_IMPLEMENTATION_GUIDE.md]'):
            lines[idx] = update_table_line_count(
                line, row_counts['01_IMPLEMENTATION_GUIDE.md'], column_index=1
            )
        elif line.startswith('| [adr/README.md]'):
            lines[idx] = update_table_line_count(line, row_counts['adr/README.md'], column_index=1)
        elif line.startswith('| [../../planning/README.md]'):
            lines[idx] = update_table_line_count(
                line, row_counts['planning/README.md'], column_index=1
            )

    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'
    changed = updated != content
    if changed and write:
        write_text_utf8_lf(status_path, updated)
    return changed


def _run(args) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    final_dir = repo_root / 'docs' / 'ssot'
    if not final_dir.exists():
        print('docs/ssot dir not found.', file=sys.stderr)
        return 2

    core_dir = final_dir / 'core'
    guides_dir = final_dir / 'guides'
    adr_dir = final_dir / 'adr'
    planning_dir = final_dir / 'planning'
    archives_dir = final_dir / 'archives'
    if not archives_dir.exists():
        archives_dir = final_dir.parent / 'archives' / 'final'

    core_files = list(core_dir.rglob('*.md')) if core_dir.exists() else []
    core_counts = {path.relative_to(core_dir).as_posix(): line_count(path) for path in core_files}
    core_counts_by_name = {Path(name).name: count for name, count in core_counts.items()}
    guide_files = list(guides_dir.rglob('*.md')) if guides_dir.exists() else []
    guide_counts = {
        path.relative_to(guides_dir).as_posix(): line_count(path) for path in guide_files
    }

    adr_files = list(adr_dir.glob('*.md'))
    adr_lines = sum_lines(adr_files)
    adr_files_count = len(adr_files)

    planning_files = list(planning_dir.rglob('*.md'))
    planning_lines = sum_lines(planning_files)
    planning_files_count = len(planning_files)
    planning_readme = planning_dir / 'README.md'
    planning_readme_lines = line_count(planning_readme) if planning_readme.exists() else 0

    archives_files = list(archives_dir.rglob('*.md')) if archives_dir.exists() else []
    archives_lines = sum_lines(archives_files)
    archives_files_count = len(archives_files)

    core_lines = sum(core_counts.values())
    guides_lines_total = sum(guide_counts.values())
    guides_files_total = len(guide_files)
    active_lines = core_lines + guides_lines_total + adr_lines + planning_lines
    active_files = len(core_files) + guides_files_total + adr_files_count + planning_files_count

    core_avg = round(core_lines / float(len(core_files))) if core_files else 0
    core_max = max(core_counts.values()) if core_counts else 0

    series_00 = core_counts_by_name['01_QUICK_START.md'] + core_counts_by_name['02_EXAMPLES_FAQ.md']
    series_01 = (
        core_counts_by_name['01_LAYERS_DSL.md'] + core_counts_by_name['02_CONCURRENCY_GRAPH.md']
    )
    series_02 = (
        core_counts_by_name['01_CORE_TYPES_SPEC.md'] + core_counts_by_name['02_ADVANCED_TYPES.md']
    )
    series_03 = (
        core_counts_by_name['01_CORE_TYPES_IMPLEMENTATION.md']
        + core_counts_by_name['02_DI_SYSTEM.md']
        + core_counts_by_name['03_UTILITIES.md']
        + core_counts_by_name['04_HOOKS_PLUGINS.md']
        + core_counts_by_name['05_TESTING.md']
    )
    series_03_abc = (
        core_counts_by_name['01_CORE_TYPES_IMPLEMENTATION.md']
        + core_counts_by_name['02_DI_SYSTEM.md']
        + core_counts_by_name['03_UTILITIES.md']
    )
    series_03_de = core_counts_by_name['04_HOOKS_PLUGINS.md'] + core_counts_by_name['05_TESTING.md']
    series_04 = (
        core_counts_by_name['01_COMPILATION_CACHE.md']
        + core_counts_by_name['02_LIFECYCLE_DIAGNOSTICS.md']
    )

    adr_readme = adr_dir / 'README.md'
    adr_readme_lines = line_count(adr_readme) if adr_readme.exists() else 0

    counts = {
        'core': core_counts,
        'guides': guide_counts,
        'totals': {
            'core_lines': core_lines,
            'core_files': len(core_files),
            'guides_lines': guides_lines_total,
            'guides_files': guides_files_total,
            'adr_lines': adr_lines,
            'adr_files': adr_files_count,
            'planning_lines': planning_lines,
            'planning_files': planning_files_count,
            'planning_readme_lines': planning_readme_lines,
            'archives_lines': archives_lines,
            'archives_files': archives_files_count,
            'active_lines': active_lines,
            'active_files': active_files,
            'core_avg': core_avg,
            'core_max': core_max,
            'series_00': series_00,
            'series_01': series_01,
            'series_02': series_02,
            'series_03': series_03,
            'series_03_abc': series_03_abc,
            'series_03_de': series_03_de,
            'series_04': series_04,
            'adr_readme_lines': adr_readme_lines,
        },
    }

    readme_changed = update_readme(final_dir / 'README.md', counts, write=not args.check)
    status_changed = update_project_status(
        core_dir / '00' / '00_STATUS.md', counts, write=not args.check
    )

    print('Updated counts:')
    print(f'  core lines: {core_lines}')
    print(f'  guides lines: {guides_lines_total}')
    print(f'  adr lines: {adr_lines}')
    print(f'  planning lines: {planning_lines}')
    print(f'  archives lines: {archives_lines}')
    print(f'  active lines: {active_lines}')

    if args.check and (readme_changed or status_changed):
        print('Design doc counts are out of date. Run scripts/sync/update_design_doc_counts.py')
        return 1
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
