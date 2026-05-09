"""Module-layout main/entrypoint section helpers.

Responsibility: Enforce `main()` and `__main__` block discipline plus alias-shell rejection.
Usage: Import from the module-layout checker and focused entrypoint-rule tests.
Boundary: Main and entrypoint semantics only; Typer placement stays in sibling helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional

from di_effect_tooling.repo.module_layout.rules.bootstrap import has_main_guard
from di_effect_tooling.repo.module_layout.rules.bootstrap import is_main_factory_assignment
from di_effect_tooling.repo.module_layout.rules.bootstrap import main_def_line
from di_effect_tooling.repo.module_layout.rules.bootstrap import main_guard_span
from di_effect_tooling.repo.module_layout.rules.bootstrap import main_import_line
from di_effect_tooling.repo.module_layout.rules.sections.parsing import section_bounds

# ============================================================================
# Public API
# ============================================================================


def main_section_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[str]:
    """Return Main and Entrypoint section violations."""
    if context not in (
        'script',
        'script_shared',
        'tool',
        'example',
        'entrypoint',
        'package_cli',
        'checker_engine',
        'cli_aggregator',
    ):
        return []
    issues: List[str] = []
    alias_issue = _main_alias_shell_issue(tree)
    if alias_issue is not None:
        issues.append(alias_issue)
        return issues
    imports_start, imports_end = section_bounds(lines, 'Imports')
    main_start, main_end = section_bounds(lines, 'Main')
    entrypoint_start, entrypoint_end = section_bounds(lines, 'Entrypoint')
    main_def_start = main_def_line(tree)
    main_import_start = main_import_line(tree)
    guard_start, _guard_end = main_guard_span(tree)

    issue = _main_entrypoint_section_presence_issue(
        main_def_start=main_def_start,
        main_import_start=main_import_start,
        guard_start=guard_start,
        imports_start=imports_start,
        imports_end=imports_end,
        main_start=main_start,
        main_end=main_end,
        entrypoint_start=entrypoint_start,
        entrypoint_end=entrypoint_end,
    )
    if issue:
        issues.append(issue)
        return issues

    if main_start is not None and main_end is not None:
        issue = _main_section_content_issue(tree, main_start=main_start, main_end=main_end)
        if issue:
            issues.append(issue)
    if entrypoint_start is not None and entrypoint_end is not None:
        issue = _entrypoint_section_content_issue(
            tree,
            entrypoint_start=entrypoint_start,
            entrypoint_end=entrypoint_end,
        )
        if issue:
            issues.append(issue)
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _main_import_alias_issue(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.ImportFrom):
        for alias in node.names:
            if alias.asname == 'main' and alias.name != 'main':
                return (
                    'do not alias imported callables to main; import the canonical callable '
                    'directly'
                )
        return None
    if not isinstance(node, ast.Import):
        return None
    for alias in node.names:
        if alias.asname == 'main':
            return (
                'do not alias imported modules or callables to main; call the canonical '
                'surface directly'
            )
    return None


def _main_assignment_alias_issue(node: ast.AST) -> Optional[str]:
    target = None
    value = None
    if isinstance(node, ast.Assign):
        if len(node.targets) != 1:
            return None
        target = node.targets[0]
        value = node.value
    elif isinstance(node, ast.AnnAssign):
        target = node.target
        value = node.value
    else:
        return None
    if not isinstance(target, ast.Name) or target.id != 'main' or value is None:
        return None
    if isinstance(value, (ast.Name, ast.Attribute)):
        return (
            'do not bind main via alias assignment; define main() or call the canonical '
            'callable directly'
        )
    return None


def _main_alias_shell_issue(tree: ast.Module) -> Optional[str]:
    if not has_main_guard(tree):
        return None
    for node in tree.body:
        issue = _main_import_alias_issue(node) or _main_assignment_alias_issue(node)
        if issue is not None:
            return issue
    return None


def _main_entrypoint_section_presence_issue(
    *,
    main_def_start: Optional[int],
    main_import_start: Optional[int],
    guard_start: Optional[int],
    imports_start: Optional[int],
    imports_end: Optional[int],
    main_start: Optional[int],
    main_end: Optional[int],
    entrypoint_start: Optional[int],
    entrypoint_end: Optional[int],
) -> Optional[str]:
    guard_issue = _main_guard_section_issue(
        main_def_start=main_def_start,
        main_import_start=main_import_start,
        guard_start=guard_start,
        entrypoint_start=entrypoint_start,
        entrypoint_end=entrypoint_end,
    )
    if guard_issue is not None:
        return guard_issue
    if _is_main_import_bound_surface(
        main_def_start=main_def_start,
        main_import_start=main_import_start,
        imports_start=imports_start,
        imports_end=imports_end,
        main_start=main_start,
        main_end=main_end,
    ):
        return None
    if main_def_start is None or main_start is None or main_end is None:
        return None
    if not (main_start <= main_def_start <= main_end):
        return 'main() must be defined in the Main section'
    return None


def _main_guard_section_issue(
    *,
    main_def_start: Optional[int],
    main_import_start: Optional[int],
    guard_start: Optional[int],
    entrypoint_start: Optional[int],
    entrypoint_end: Optional[int],
) -> Optional[str]:
    if guard_start is None:
        return None
    if main_def_start is None and main_import_start is None:
        return 'Missing main() for __main__ block'
    if entrypoint_start is None or entrypoint_end is None:
        return 'Missing Entrypoint section for __main__ block'
    if not (entrypoint_start <= guard_start <= entrypoint_end):
        return '__main__ block must be in the Entrypoint section'
    return None


def _is_main_import_bound_surface(
    *,
    main_def_start: Optional[int],
    main_import_start: Optional[int],
    imports_start: Optional[int],
    imports_end: Optional[int],
    main_start: Optional[int],
    main_end: Optional[int],
) -> bool:
    return (
        main_import_start is not None
        and (main_def_start is None or main_def_start == main_import_start)
        and (
            _line_in_span(main_import_start, start=imports_start, end=imports_end)
            or _line_in_span(main_import_start, start=main_start, end=main_end)
        )
    )


def _line_in_span(line: int, *, start: Optional[int], end: Optional[int]) -> bool:
    return start is not None and end is not None and start <= line <= end


def _main_section_content_issue(
    tree: ast.Module,
    *,
    main_start: int,
    main_end: int,
) -> Optional[str]:
    for node in tree.body:
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        if start < main_start or start > main_end:
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == 'main':
            continue
        if is_main_factory_assignment(node):
            continue
        return 'Main section must only contain main() or a canonical main declaration'
    return None


def _entrypoint_section_content_issue(
    tree: ast.Module,
    *,
    entrypoint_start: int,
    entrypoint_end: int,
) -> Optional[str]:
    has_guard = False
    for node in tree.body:
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        index = start - 1
        if index < entrypoint_start or index >= entrypoint_end:
            continue
        if isinstance(node, ast.If) and has_main_guard(ast.Module(body=[node], type_ignores=[])):
            has_guard = True
            continue
        return 'Entrypoint section must only contain __main__ block'
    if not has_guard:
        return 'Entrypoint section must define __main__ block'
    return None
