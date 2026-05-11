"""Shared divider-spacing policy for module-layout sections.

Responsibility: define the single rule source for blank lines around divider boundaries.
Usage: import from module-layout checkers and renderers that need top-level definition adjacency.
Boundary: divider-adjacent spacing only; section ordering and content validation stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Sequence
from typing import Tuple
from typing import Union

from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_BLANK_ADJACENT
from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_BLANK_DEFAULT

# ============================================================================
# Types and Constants
# ============================================================================

DefinitionNode = Union[ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef]
DefinitionSpan = Tuple[int, int]
TOP_LEVEL_DEFINITION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)

# ============================================================================
# Public API
# ============================================================================


def top_level_definition_spans(tree: ast.Module) -> List[DefinitionSpan]:
    """Return source-line spans for top-level definitions, including decorators."""
    spans: List[DefinitionSpan] = []
    for node in tree.body:
        if not isinstance(node, TOP_LEVEL_DEFINITION_NODES):
            continue
        start = _definition_start_line(node)
        end = getattr(node, 'end_lineno', None)
        if start is None or end is None:
            continue
        spans.append((start, int(end)))
    return spans


def expected_blank_before_divider(
    before_idx: int,
    definition_spans: Sequence[DefinitionSpan],
) -> int:
    """Return required blank lines before a divider block in parsed source."""
    line_number = before_idx + 1
    if _line_inside_definition(line_number, definition_spans):
        return DIVIDER_BLANK_ADJACENT
    return DIVIDER_BLANK_DEFAULT


def expected_blank_after_divider(
    after_idx: int,
    definition_spans: Sequence[DefinitionSpan],
) -> int:
    """Return required blank lines after a divider block in parsed source."""
    line_number = after_idx + 1
    if _line_starts_definition(line_number, definition_spans):
        return DIVIDER_BLANK_ADJACENT
    return DIVIDER_BLANK_DEFAULT


def expected_blank_before_rendered_divider(previous_lines: Sequence[str]) -> int:
    """Return rendered blank lines before a divider after prior section content."""
    if _section_ends_with_top_level_definition(previous_lines):
        return DIVIDER_BLANK_ADJACENT
    return DIVIDER_BLANK_DEFAULT


def expected_blank_after_rendered_divider(next_lines: Sequence[str]) -> int:
    """Return rendered blank lines after a divider before next section content."""
    line = _first_content_line(next_lines)
    if line is not None and line_starts_top_level_definition_text(line):
        return DIVIDER_BLANK_ADJACENT
    return DIVIDER_BLANK_DEFAULT


def line_starts_top_level_definition_text(line: str) -> bool:
    """Return whether a source line begins a top-level def/class or decorator."""
    stripped = line.lstrip()
    if line != stripped:
        return False
    return stripped.startswith(('@', 'def ', 'async def ', 'class '))


# ============================================================================
# Private Helpers
# ============================================================================


def _definition_start_line(node: DefinitionNode) -> int:
    line_numbers = [int(node.lineno)]
    decorators = getattr(node, 'decorator_list', ())
    for decorator in decorators:
        line_numbers.append(int(decorator.lineno))
    return min(line_numbers)


def _line_inside_definition(
    line_number: int,
    definition_spans: Sequence[DefinitionSpan],
) -> bool:
    return any(start <= line_number <= end for start, end in definition_spans)


def _line_starts_definition(
    line_number: int,
    definition_spans: Sequence[DefinitionSpan],
) -> bool:
    return any(line_number == start for start, _end in definition_spans)


def _section_ends_with_top_level_definition(lines: Sequence[str]) -> bool:
    normalized = _strip_blank_edges(lines)
    if not normalized:
        return False
    source = '\n'.join(normalized) + '\n'
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return line_starts_top_level_definition_text(normalized[-1])
    last_line = len(normalized)
    return _line_inside_definition(last_line, top_level_definition_spans(tree))


def _first_content_line(lines: Sequence[str]) -> Union[str, None]:
    for line in lines:
        if line.strip():
            return line
    return None


def _strip_blank_edges(lines: Sequence[str]) -> List[str]:
    output = list(lines)
    while output and output[0].strip() == '':
        output.pop(0)
    while output and output[-1].strip() == '':
        output.pop()
    return output
