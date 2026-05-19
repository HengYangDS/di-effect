"""Module-layout export-section normalization helpers.

Responsibility: strip legacy ``__all__`` exports and Exports sections from normalized modules.
Usage: import from normalization control before section reordering.
Boundary: export-section cleanup only; AST parsing and file IO stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import ast

# ============================================================================
# Public API
# ============================================================================


def sync_literal_exports(
    sections: list[tuple[str, list[str]]],
    tree: ast.Module | None,
    *,
    context: str,
    exports_policy: str = 'forbidden',
) -> list[tuple[str, list[str]]]:
    """Return normalized sections with legacy export surfaces removed."""
    _ = (tree, context, exports_policy)
    return _without_export_surface(sections)


# ============================================================================
# Private Helpers
# ============================================================================


def _without_export_surface(
    sections: list[tuple[str, list[str]]],
) -> list[tuple[str, list[str]]]:
    output: list[tuple[str, list[str]]] = []
    for name, content in sections:
        if name == 'Exports':
            continue
        cleaned = _without_all_assignments(content)
        output.append((name, cleaned))
    return output


def _without_all_assignments(lines: list[str]) -> list[str]:
    output: list[str] = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if _is_all_assignment_start(line):
            idx = _skip_all_assignment(lines, idx)
            continue
        output.append(line)
        idx += 1
    return output


def _is_all_assignment_start(line: str) -> bool:
    if line != line.lstrip():
        return False
    stripped = line.strip()
    return stripped.startswith(
        (
            '__all__ =',
            '__all__=',
            '__all__: ',
            '__all__:',
            '__all__ +=',
            '__all__+=',
        )
    )


def _skip_all_assignment(lines: list[str], start: int) -> int:
    idx = start + 1
    balance = _bracket_balance(lines[start])
    if lines[start].rstrip().endswith('\\'):
        while idx < len(lines) and lines[idx - 1].rstrip().endswith('\\'):
            idx += 1
        return idx
    while idx < len(lines) and balance > 0:
        balance += _bracket_balance(lines[idx])
        idx += 1
    return idx


def _bracket_balance(line: str) -> int:
    return (
        line.count('[')
        + line.count('(')
        + line.count('{')
        - line.count(']')
        - line.count(')')
        - line.count('}')
    )
