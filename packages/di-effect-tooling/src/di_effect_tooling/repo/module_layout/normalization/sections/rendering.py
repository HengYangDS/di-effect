"""Module-layout section-rendering helpers.

Responsibility: Render canonical section partitions back into normalized source lines with stable
spacing.
Usage: Import from normalization control helpers.
Boundary: Rendering only; import formatting belongs to ruff/isort, and ordinary code-block
whitespace belongs to the Python formatter rather than module-layout normalization.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.normalization.sections.partition import has_real_content
from di_effect_tooling.repo.module_layout.normalization.sections.partition import strip_blank_edges
from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE
from di_effect_tooling.repo.module_layout.rules.sections.dividers.spacing_policy import (
    expected_blank_after_rendered_divider,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.spacing_policy import (
    expected_blank_before_rendered_divider,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.spacing_policy import (
    line_starts_top_level_definition_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_SPACING_BLOCK_COUNT = 2

# ============================================================================
# Public API
# ============================================================================


def render_sections(
    prefix: List[str],
    sections: List[Tuple[str, List[str]]],
    suffix: List[str],
    *,
    normalize_top_level_spacing: bool = False,
) -> List[str]:
    """Render canonical divider sections back to normalized source lines."""
    output: List[str] = []
    prefix = strip_blank_edges(prefix)
    if prefix:
        output.extend(prefix)

    previous_section_lines: List[str] = []
    for name, section_lines in sections:
        if name == 'Imports':
            normalized_lines = strip_blank_edges(section_lines)
        else:
            normalized_lines = _normalize_section_lines(
                section_lines,
                normalize_top_level_spacing=normalize_top_level_spacing,
            )
        if name == 'CLI':
            normalized_lines = _normalize_cli_section_lines(normalized_lines)
        if not has_real_content(normalized_lines):
            continue
        if output:
            while output and output[-1].strip() == '':
                output.pop()
            output.extend([''] * expected_blank_before_rendered_divider(previous_section_lines))
        output.append(DIVIDER_LINE)
        output.append(f'# {name}')
        output.append(DIVIDER_LINE)
        output.extend([''] * expected_blank_after_rendered_divider(normalized_lines))
        output.extend(normalized_lines)
        previous_section_lines = normalized_lines

    suffix = strip_blank_edges(suffix)
    if suffix:
        if output and output[-1].strip() != '':
            output.extend([''] * expected_blank_before_rendered_divider(previous_section_lines))
        output.extend(suffix)
    return output


# ============================================================================
# Private Helpers
# ============================================================================


def _reattach_decorator_blocks(lines: List[str]) -> List[str]:
    """Remove blank gaps that make a top-level decorator block no longer bind."""
    output: List[str] = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if (
            line.strip() == ''
            and _previous_block_is_top_level_decorator(lines, idx)
            and _next_nonblank_continues_top_level_definition(lines, idx)
        ):
            idx += 1
            continue
        output.append(line)
        if line_starts_top_level_definition_text(line) and line.lstrip().startswith('@'):
            lookahead = idx + 1
            while lookahead < len(lines) and lines[lookahead].strip() == '':
                lookahead += 1
            if lookahead < len(lines) and line_starts_top_level_definition_text(lines[lookahead]):
                idx = lookahead
                continue
        idx += 1
    return output


def _previous_block_is_top_level_decorator(lines: List[str], index: int) -> bool:
    cursor = index - 1
    while cursor >= 0:
        line = lines[cursor]
        stripped = line.strip()
        if not stripped:
            cursor -= 1
            continue
        if line == line.lstrip():
            if stripped.startswith('@'):
                return True
            if stripped.startswith(('def ', 'async def ', 'class ')):
                return False
            if stripped not in {')', ']', '}'}:
                return False
        cursor -= 1
    return False


def _next_nonblank_continues_top_level_definition(lines: List[str], index: int) -> bool:
    cursor = index + 1
    while cursor < len(lines):
        line = lines[cursor]
        stripped = line.strip()
        if not stripped:
            cursor += 1
            continue
        return line_starts_top_level_definition_text(line)
    return False


def _normalize_section_lines(
    lines: List[str],
    *,
    normalize_top_level_spacing: bool,
) -> List[str]:
    normalized = strip_blank_edges(lines)
    if not normalized:
        return []
    normalized = strip_blank_edges(_reattach_decorator_blocks(normalized))
    if not normalize_top_level_spacing:
        return normalized
    return _normalize_top_level_block_spacing(normalized)


def _normalize_top_level_block_spacing(lines: List[str]) -> List[str]:
    source = '\n'.join(lines) + '\n'
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return lines
    blocks = _top_level_blocks(lines, tree)
    if len(blocks) < _MIN_SPACING_BLOCK_COUNT:
        return lines

    output: List[str] = []
    previous_node: Optional[ast.AST] = None
    for index, (_start, _end, node, block_lines) in enumerate(blocks):
        if index > 0 and _definition_spacing_required(previous_node, node):
            cleaned = strip_blank_edges(block_lines)
            if not cleaned:
                previous_node = node
                continue
            while output and output[-1].strip() == '':
                output.pop()
            output.extend(['', ''])
            output.extend(cleaned)
        else:
            output.extend(strip_blank_edges(block_lines) if index == 0 else block_lines)
        previous_node = node
    return strip_blank_edges(output)


def _definition_spacing_required(previous_node: Optional[ast.AST], current_node: ast.AST) -> bool:
    definition_types = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    return isinstance(previous_node, definition_types) or isinstance(current_node, definition_types)


def _normalize_cli_section_lines(lines: List[str]) -> List[str]:
    if not lines:
        return lines
    source = '\n'.join(lines) + '\n'
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return lines
    blocks = _top_level_blocks(lines, tree)
    if not blocks:
        return lines
    cli_assignment_blocks = [block for block in blocks if _is_cli_assignment_node(block[2])]
    if not cli_assignment_blocks:
        return lines
    other_blocks = [block for block in blocks if not _is_cli_assignment_node(block[2])]
    if not other_blocks:
        return lines
    ordered = cli_assignment_blocks + other_blocks
    output: List[str] = []
    for _start, _end, _node, block_lines in ordered:
        cleaned = strip_blank_edges(block_lines)
        if not cleaned:
            continue
        if output:
            output.extend([''] * expected_blank_after_rendered_divider(cleaned))
        output.extend(cleaned)
    return strip_blank_edges(output)


def _top_level_blocks(
    lines: List[str],
    tree: ast.Module,
) -> List[Tuple[int, int, ast.AST, List[str]]]:
    blocks: List[Tuple[int, int, ast.AST, List[str]]] = []
    cursor = 0
    for node in tree.body:
        start = getattr(node, 'lineno', None)
        end = getattr(node, 'end_lineno', start)
        if start is None or end is None:
            continue
        start_index = min(cursor, start - 1)
        end_index = int(end)
        blocks.append((start_index, end_index, node, lines[start_index:end_index]))
        cursor = end_index
    if cursor < len(lines):
        trailing = strip_blank_edges(lines[cursor:])
        if trailing and blocks:
            start, end, node, block_lines = blocks[-1]
            blocks[-1] = (start, len(lines), node, [*block_lines, '', *trailing])
    return blocks


def _is_cli_assignment_node(node: ast.AST) -> bool:
    if not isinstance(node, (ast.Assign, ast.AnnAssign)):
        return False
    call = getattr(node, 'value', None)
    call_name = _call_name(call)
    if call_name in {'typer.Typer', 'typer.Option', 'typer.Argument'}:
        return True
    return any(name.endswith(('_OPTION', '_ARGUMENT')) for name in _assignment_target_names(node))


def _assignment_target_names(node: ast.AST) -> Tuple[str, ...]:
    names: List[str] = []
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                names.append(target.id)
    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        names.append(node.target.id)
    return tuple(names)


def _call_name(node: object) -> str:
    if not isinstance(node, ast.Call):
        return ''
    return _dotted_name(node.func)


def _dotted_name(node: object) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if not isinstance(node, ast.Attribute):
        return ''
    root = _dotted_name(node.value)
    return node.attr if not root else f'{root}.{node.attr}'
