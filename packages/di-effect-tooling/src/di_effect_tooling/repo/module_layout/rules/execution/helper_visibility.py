"""Script helper-visibility rules for module-layout governance.

Responsibility: enforce private helper naming for executable script and tool surfaces.
Usage: import from the module-layout checker when validating script helper visibility.
Boundary: script helper visibility only; section naming and public-in-section rules live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Set

from .entrypoints.typer import is_app_decorator
from .entrypoints.typer import is_mcp_tool_decorator

# ============================================================================
# Public API
# ============================================================================


def script_public_helper_violations(
    tree: ast.Module,
    context: str,
    path: Path,
    root: Path,
) -> List[str]:
    """Return public-helper violations for script-like contexts."""
    if context not in ('script', 'tool'):
        return []
    rel_parts = path.relative_to(root).parts
    if '_shared' in rel_parts:
        return []
    cli_names: Set[str] = set()
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if any(is_app_decorator(dec) or is_mcp_tool_decorator(dec) for dec in node.decorator_list):
            cli_names.add(node.name)
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        name = node.name
        if name == 'main' or name.startswith('_') or name in cli_names:
            continue
        issues.append(f'Script helper "{name}" must be private (prefix underscore)')
    return issues
