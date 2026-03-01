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
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._doc_utils import resolve_doc_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


PIPE = '\u2502'
BRANCH = '\u251c\u2500\u2500'
END = '\u2514\u2500\u2500'
MIN_TABLE_ROWS = 2

# ============================================================================
# CLI
# ============================================================================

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
    """Update design doc line counts.

    Args:
        ctx (typer.Context): Typer context.
        check (bool): Whether to only check for updates.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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


def _line_count(path: Path) -> int:
    """Return the number of lines in a file.

    Args:
        path (Path): File path.

    Returns:
        int: Line count.
    """
    with path.open('r', encoding='utf-8', errors='replace') as handle:
        return sum(1 for _ in handle)


def _sum_lines(paths: Iterable[Path]) -> int:
    """Sum line counts across paths.

    Args:
        paths (Iterable[Path]): Files to count.

    Returns:
        int: Total line count.
    """
    total = 0
    for path in paths:
        total += _line_count(path)
    return total


def _replace_first_line_marker(line: str, marker: str, new_count: int) -> str:
    """Replace the first marker count on a line.

    Args:
        line (str): Line to update.
        marker (str): Marker to locate.
        new_count (int): Replacement count.

    Returns:
        str: Updated line.
    """
    match = re.search(r'(\d+)(?=\s*' + re.escape(marker) + r')', line)
    if not match:
        return line
    start, end = match.span(1)
    return line[:start] + str(new_count) + line[end:]


def _update_table_line_count(line: str, new_count: object, column_index: int = 1) -> str:
    """Update a markdown table row count.

    Args:
        line (str): Table row line.
        new_count (object): New count value.
        column_index (int): Column index for the count.

    Returns:
        str: Updated table row line.
    """
    parts = [part.strip() for part in line.strip().strip('|').split('|')]
    if len(parts) <= column_index:
        return line
    parts[column_index] = str(new_count)
    return '| ' + ' | '.join(parts) + ' |'


def _align_markdown_table(lines: List[str], header_prefix: str) -> None:
    """Align a markdown table to column widths.

    Args:
        lines (List[str]): Markdown lines.
        header_prefix (str): Header prefix to locate.
    """
    start = None
    for idx, line in enumerate(lines):
        if line.strip().startswith(header_prefix):
            start = idx
            break
    if start is None:
        return
    end = start + 1
    while end < len(lines) and lines[end].strip().startswith('|'):
        end += 1
    table_lines = [line for line in lines[start:end] if line.strip()]
    if len(table_lines) < MIN_TABLE_ROWS:
        return
    header = [cell.strip() for cell in table_lines[0].strip('|').split('|')]
    data_rows = [[cell.strip() for cell in row.strip('|').split('|')] for row in table_lines[2:]]
    widths = [max(len(row[idx]) for row in [header, *data_rows]) for idx in range(len(header))]
    widths = [max(width, 3) for width in widths]
    aligned: List[str] = []
    aligned.append(
        '| ' + ' | '.join(header[idx].ljust(widths[idx]) for idx in range(len(widths))) + ' |'
    )
    aligned.append('| ' + ' | '.join('-' * widths[idx] for idx in range(len(widths))) + ' |')
    for row in data_rows:
        aligned.append(
            '| ' + ' | '.join(row[idx].ljust(widths[idx]) for idx in range(len(widths))) + ' |'
        )
    lines[start:end] = aligned


def _detect_section(line: str, section: Optional[str]) -> Optional[str]:
    """Detect the current tree section.

    Args:
        line (str): Line to inspect.
        section (Optional[str]): Current section name.

    Returns:
        Optional[str]: Updated section name.
    """
    if f'{BRANCH} core/' in line:
        return 'core'
    if f'{BRANCH} guides/' in line:
        return 'guides'
    if f'{BRANCH} adr/' in line:
        return 'adr'
    if f'{BRANCH} planning/' in line:
        return 'planning'
    if f'{END} archives/' in line or f'{BRANCH} archives/' in line:
        return 'archives'
    return section


def _is_tree_line(line: str) -> bool:
    """Return whether the line is part of the tree listing.

    Args:
        line (str): Line to inspect.

    Returns:
        bool: True when the line is a tree entry.
    """
    stripped = line.lstrip()
    return stripped.startswith((f'{PIPE} {BRANCH}', f'{PIPE} {END}'))


def _extract_tree_token(line: str) -> Optional[Tuple[int, str]]:
    """Extract depth and token from a tree line.

    Args:
        line (str): Line to inspect.

    Returns:
        Optional[Tuple[int, str]]: Relative depth and token, when matched.
    """
    tree_match = re.search(
        r'^(?P<prefix>(?:\s*\u2502\s*)*)(?:\u251c\u2500\u2500|\u2514\u2500\u2500)\s+(?P<token>[^\s]+)',
        line,
    )
    if not tree_match:
        return None
    prefix = tree_match.group('prefix')
    token = tree_match.group('token')
    pipe_count = prefix.count(PIPE)
    rel_depth = max(0, pipe_count - 1)
    return rel_depth, token


def _update_tree_line(
    line: str,
    *,
    stack: List[str],
    counts: Dict[str, int],
) -> Tuple[str, List[str]]:
    """Update a tree line with line counts when matched.

    Args:
        line (str): Tree line to inspect.
        stack (List[str]): Current path stack.
        counts (Dict[str, int]): Line counts per relative path.

    Returns:
        Tuple[str, List[str]]: Updated line and updated stack.
    """
    token_info = _extract_tree_token(line)
    if token_info is None:
        return line, stack
    rel_depth, token = token_info
    if token.endswith('/'):
        stack = stack[:rel_depth]
        if token not in {'core/', 'guides/'}:
            stack.append(token.rstrip('/'))
        else:
            stack = []
        return line, stack
    if token.endswith('.md'):
        stack = stack[:rel_depth]
        rel_path = '/'.join([*stack, token]) if stack else token
        if rel_path in counts:
            line = _replace_first_line_marker(line, 'lines', counts[rel_path])
    return line, stack


def _update_tree_block(lines: List[str], counts: Dict[str, Dict[str, int]]) -> None:
    """Update the tree listing block in-place.

    Args:
        lines (List[str]): Markdown lines.
        counts (Dict[str, Dict[str, int]]): Line counts by section.
    """
    section: Optional[str] = None
    core_stack: List[str] = []
    guide_stack: List[str] = []
    totals = counts['totals']
    for idx, line in enumerate(lines):
        section = _detect_section(line, section)
        if section == 'guides' and f'{BRANCH} guides/' in line:
            guide_stack = []
        if _is_tree_line(line):
            match = re.search(r'\u2500\u2500\s+([^\s]+\.md)', line)
            if match and section == 'planning' and match.group(1) == 'README.md':
                lines[idx] = _replace_first_line_marker(
                    line, 'lines', totals['planning_readme_lines']
                )
        if section == 'core':
            updated, core_stack = _update_tree_line(
                line,
                stack=core_stack,
                counts=counts['core'],
            )
            lines[idx] = updated
        elif section == 'guides':
            updated, guide_stack = _update_tree_line(
                line,
                stack=guide_stack,
                counts=counts['guides'],
            )
            lines[idx] = updated


def _update_explicit_refs(lines: List[str], counts: Dict[str, Dict[str, int]]) -> None:
    """Update explicit references to line counts in-place.

    Args:
        lines (List[str]): Markdown lines.
        counts (Dict[str, Dict[str, int]]): Line counts by section.
    """
    core_counts = counts['core']
    guide_counts = counts['guides']
    for idx, line in enumerate(lines):
        for rel_path, count in core_counts.items():
            token = f'core/{rel_path}'
            if token in line:
                lines[idx] = _replace_first_line_marker(lines[idx], 'lines', count)
        for filename, count in guide_counts.items():
            token = f'guides/{filename}'
            if token in line:
                lines[idx] = _replace_first_line_marker(lines[idx], 'lines', count)


def _update_stats_table(lines: List[str], totals: Dict[str, int]) -> None:
    """Update the stats table counts in-place.

    Args:
        lines (List[str]): Markdown lines.
        totals (Dict[str, int]): Total count summary.
    """
    for idx, line in enumerate(lines):
        if line.startswith('| Core design (core/)'):
            lines[idx] = _update_table_line_count(line, totals['core_files'], column_index=1)
            lines[idx] = _update_table_line_count(lines[idx], totals['core_lines'], column_index=2)
        elif line.startswith('| ADR (adr/)'):
            lines[idx] = _update_table_line_count(line, totals['adr_files'], column_index=1)
            lines[idx] = _update_table_line_count(lines[idx], totals['adr_lines'], column_index=2)
        elif line.startswith('| Developer guides (guides/)'):
            lines[idx] = _update_table_line_count(line, totals['guides_files'], column_index=1)
            lines[idx] = _update_table_line_count(
                lines[idx], totals['guides_lines'], column_index=2
            )
        elif line.startswith('| Planning docs (planning/)'):
            lines[idx] = _update_table_line_count(line, totals['planning_files'], column_index=1)
            lines[idx] = _update_table_line_count(
                lines[idx], totals['planning_lines'], column_index=2
            )
        elif line.startswith('| **Active docs total**'):
            lines[idx] = _update_table_line_count(
                line, f'**{totals["active_files"]}**', column_index=1
            )
            lines[idx] = _update_table_line_count(
                lines[idx], f'**{totals["active_lines"]}**', column_index=2
            )


def _update_readme(
    readme_path: Path,
    counts: Dict[str, Dict[str, int]],
    write: bool,
) -> bool:
    """Update the SSOT README counts.

    Args:
        readme_path (Path): README path to update.
        counts (Dict[str, Dict[str, int]]): Line counts by section.
        write (bool): Whether to write changes.

    Returns:
        bool: True when changes were applied.
    """
    if not readme_path.exists():
        return False
    content = read_text(readme_path, encoding='utf-8-sig')
    lines = content.splitlines()

    _update_tree_block(lines, counts)
    _update_explicit_refs(lines, counts)
    _update_stats_table(lines, counts['totals'])

    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'
    changed = updated != content
    if changed and write:
        write_text(readme_path, updated, encoding='utf-8', newline='\n')
    return changed


def _update_project_status(
    status_path: Path, counts: Dict[str, Dict[str, int]], write: bool
) -> bool:
    """Update the core status table counts.

    Args:
        status_path (Path): Status document path.
        counts (Dict[str, Dict[str, int]]): Line counts by section.
        write (bool): Whether to write changes.

    Returns:
        bool: True when changes were applied.
    """
    if not status_path.exists():
        return False
    content = read_text(status_path, encoding='utf-8-sig')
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

    patterns = [
        (('| [../00/01_QUICK_START.md]',), '01_QUICK_START.md'),
        (('| [../00/02_EXAMPLES_FAQ.md]',), '02_EXAMPLES_FAQ.md'),
        (('[01_LAYERS_DSL.md', '[02_CONCURRENCY_GRAPH.md'), '01_01+01_02'),
        (('[01_CORE_TYPES_SPEC.md', '[02_ADVANCED_TYPES.md'), '02_01+02_02'),
        (('[01_CORE_TYPES_IMPLEMENTATION.md', '[02_DI_SYSTEM.md'), '03_01+03_02+03_03'),
        (('[04_HOOKS_PLUGINS.md', '[05_TESTING.md'), '03_04+03_05'),
        (('[01_COMPILATION_CACHE.md', '[02_LIFECYCLE_DIAGNOSTICS.md'), '04_01+04_02'),
        (('| [../05/01_IMPLEMENTATION_GUIDE.md]',), '01_IMPLEMENTATION_GUIDE.md'),
        (('| [adr/README.md]',), 'adr/README.md'),
        (('| [../../planning/README.md]',), 'planning/README.md'),
    ]

    for idx, line in enumerate(lines):
        for tokens, key in patterns:
            if _matches_all(line, tokens):
                lines[idx] = _update_table_line_count(line, row_counts[key], column_index=1)
                break

    _align_markdown_table(lines, '| Document')

    updated = '\n'.join(lines)
    if content.endswith('\n'):
        updated += '\n'
    changed = updated != content
    if changed and write:
        write_text(status_path, updated, encoding='utf-8', newline='\n')
    return changed


def _matches_all(line: str, tokens: Iterable[str]) -> bool:
    """Return True when all tokens are present in a line.

    Args:
        line (str): Line to inspect.
        tokens (Iterable[str]): Tokens to check.

    Returns:
        bool: True when all tokens are present.
    """
    return all(token in line for token in tokens)


def _iter_markdown_files(root: Path, docs_root: Path) -> List[Path]:
    """Collect markdown files under the docs root.

    Args:
        root (Path): Repository root.
        docs_root (Path): Documentation root directory.

    Returns:
        List[Path]: Markdown file paths.
    """
    if not docs_root.exists():
        return []
    return resolve_doc_paths(docs_root, repo_root=root)


def _run(args: SimpleNamespace) -> int:
    """Execute the design doc count update.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.
    """
    root = repo_root()
    final_dir = root / 'docs' / 'ssot'
    if not final_dir.exists():
        emit_line('docs/ssot dir not found.', file=sys.stderr)
        return 2

    core_dir = final_dir / 'core'
    guides_dir = final_dir / 'guides'
    adr_dir = final_dir / 'adr'
    planning_dir = final_dir / 'planning'
    archives_dir = final_dir / 'archives'
    if not archives_dir.exists():
        archives_dir = final_dir.parent / 'archives' / 'final'

    core_files = _iter_markdown_files(root, core_dir)
    core_counts = {path.relative_to(core_dir).as_posix(): _line_count(path) for path in core_files}
    core_counts_by_name = {Path(name).name: count for name, count in core_counts.items()}
    guide_files = _iter_markdown_files(root, guides_dir)
    guide_counts = {
        path.relative_to(guides_dir).as_posix(): _line_count(path) for path in guide_files
    }

    adr_files = iter_paths_by_root_glob(adr_dir, ['*.md'], include_dirs=False)
    adr_lines = _sum_lines(adr_files)
    adr_files_count = len(adr_files)

    planning_files = _iter_markdown_files(root, planning_dir)
    planning_lines = _sum_lines(planning_files)
    planning_files_count = len(planning_files)
    planning_readme = planning_dir / 'README.md'
    planning_readme_lines = _line_count(planning_readme) if planning_readme.exists() else 0

    archives_files = _iter_markdown_files(root, archives_dir)
    archives_lines = _sum_lines(archives_files)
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
    adr_readme_lines = _line_count(adr_readme) if adr_readme.exists() else 0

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

    readme_changed = _update_readme(final_dir / 'README.md', counts, write=not args.check)
    status_changed = _update_project_status(
        core_dir / '00' / '00_STATUS.md', counts, write=not args.check
    )

    emit_line('Updated counts:')
    emit_line(f'  core lines: {core_lines}')
    emit_line(f'  guides lines: {guides_lines_total}')
    emit_line(f'  adr lines: {adr_lines}')
    emit_line(f'  planning lines: {planning_lines}')
    emit_line(f'  archives lines: {archives_lines}')
    emit_line(f'  active lines: {active_lines}')

    if args.check and (readme_changed or status_changed):
        emit_line('Design doc counts are out of date. Run scripts/sync/update_design_doc_counts.py')
        return 1
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
