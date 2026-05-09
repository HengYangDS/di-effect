"""Module-layout Typer entrypoint-placement helpers.

Responsibility: Enforce Typer app, option, argument, and command placement within the CLI section.
Usage: Import from the module-layout checker and focused entrypoint-rule tests.
Boundary: Typer placement only; `main` and `__main__` semantics stay in sibling helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.rules.sections.parsing import extract_sections

# ============================================================================
# Public API
# ============================================================================


def has_typer_surface(tree: ast.Module) -> bool:
    """Return whether one module declares a Typer app, option, argument, or command."""
    if _typer_cli_assignments(tree):
        return True
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if any(is_app_decorator(dec) for dec in node.decorator_list):
            return True
    return False


def typer_app_placement_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[str]:
    """Return Typer app/option/argument placement violations."""
    if context not in ('script', 'script_shared', 'tool', 'entrypoint', 'package_cli'):
        return []
    assignments = _typer_cli_assignments(tree)
    if not assignments:
        return []

    cli_start, cli_end = _cli_section_bounds(lines)
    if cli_start is None or cli_end is None:
        return ['Missing CLI section for Typer app/options']

    issues: List[str] = []
    for start, end, kind in assignments:
        start_index = start - 1
        end_index = end - 1
        if start_index < cli_start or end_index >= cli_end:
            label = 'app' if kind == 'Typer' else kind.lower()
            issues.append(f'Typer {label} must be defined in the CLI section')
    return issues


def is_app_decorator(node: ast.AST) -> bool:
    """Return whether one decorator targets ``app.command`` or ``app.callback``."""
    target = node
    if isinstance(node, ast.Call):
        target = node.func
    if not isinstance(target, ast.Attribute):
        return False
    if target.attr not in ('command', 'callback'):
        return False
    value = target.value
    return isinstance(value, ast.Name) and value.id == 'app'


def is_mcp_tool_decorator(node: ast.AST) -> bool:
    """Return whether one decorator targets ``mcp.tool``."""
    target = node
    if isinstance(node, ast.Call):
        target = node.func
    if not isinstance(target, ast.Attribute):
        return False
    if target.attr != 'tool':
        return False
    return isinstance(target.value, ast.Name) and target.value.id == 'mcp'


def typer_command_placement_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[str]:
    """Return Typer command placement violations."""
    if context not in ('script', 'script_shared', 'tool', 'entrypoint', 'package_cli'):
        return []
    commands: List[Tuple[int, int, str]] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not any(is_app_decorator(dec) for dec in node.decorator_list):
            continue
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        end = getattr(node, 'end_lineno', None) or start
        commands.append((start, end, node.name))

    if not commands:
        return []

    cli_start, cli_end = _cli_section_bounds(lines)
    if cli_start is None or cli_end is None:
        return ['Missing CLI section for Typer commands']

    issues: List[str] = []
    for start, end, name in commands:
        start_index = start - 1
        end_index = end - 1
        if start_index < cli_start or end_index >= cli_end:
            issues.append(f'Typer command "{name}" must be defined in the CLI section')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _typer_cli_assignments(tree: ast.Module) -> List[Tuple[int, int, str]]:
    assignments: List[Tuple[int, int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(node.value, ast.Call):
            call = node.value
        else:
            continue
        func = call.func
        if not isinstance(func, ast.Attribute):
            continue
        if not isinstance(func.value, ast.Name) or func.value.id != 'typer':
            continue
        if func.attr not in ('Typer', 'Option', 'Argument'):
            continue
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        end = getattr(node, 'end_lineno', None) or start
        assignments.append((start, end, func.attr))
    return assignments


def _cli_section_bounds(lines: List[str]) -> Tuple[Optional[int], Optional[int]]:
    for name, start, end in extract_sections(lines):
        if name == 'CLI':
            return start + 3, end
    return None, None
