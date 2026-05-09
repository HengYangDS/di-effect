"""Python source-resolution helpers for execution-boundary scanners.

Responsibility: parse Python files and expand direct import dependencies needed by boundary checks.
Usage: call from hook and CI surface scanners before marker validation.
Boundary: Python source reads only; no policy loading or diagnostics formatting.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.python_ast.resolution.imports import collect_relative_import_modules

# ============================================================================
# Public API
# ============================================================================


def parse_python_file(path: Path, *, root: Optional[Path] = None) -> Optional[ast.Module]:
    """Parse one Python file, returning ``None`` when the source is unavailable or invalid."""
    try:
        filename = path.relative_to(root).as_posix() if root is not None else path.as_posix()
    except ValueError:
        filename = path.as_posix()
    try:
        return ast.parse(read_text(path, encoding='utf-8'), filename=filename)
    except (OSError, SyntaxError):
        return None


def strip_module_docstring(body: Sequence[ast.stmt]) -> List[ast.stmt]:
    """Return module body statements after an optional leading docstring."""
    statements = list(body)
    if (
        statements
        and isinstance(statements[0], ast.Expr)
        and isinstance(statements[0].value, ast.Constant)
        and isinstance(statements[0].value.value, str)
    ):
        return statements[1:]
    return statements


def resolve_absolute_importfrom_path(
    root: Path,
    node: ast.ImportFrom,
    *,
    module_root: Path,
) -> Optional[Path]:
    """Resolve one absolute ``from module import ...`` node to a repo file path."""
    if node.level != 0 or node.module is None:
        return None
    module_path = module_root.joinpath(*node.module.split('.'))
    return root / module_path.with_suffix('.py')


def collect_top_level_absolute_importfrom_paths(
    root: Path,
    source_path: Path,
    *,
    module_root: Path,
) -> Tuple[Path, ...]:
    """Return direct top-level absolute import paths beneath one repo module root."""
    tree = parse_python_file(source_path, root=root)
    if tree is None:
        return ()
    paths: List[Path] = []
    for node in strip_module_docstring(tree.body):
        if not isinstance(node, ast.ImportFrom):
            continue
        path = resolve_absolute_importfrom_path(root, node, module_root=module_root)
        if path is None or path in paths:
            continue
        paths.append(path)
    return tuple(paths)


def collect_package_relative_import_paths(root: Path, module_path: Path) -> Tuple[Path, ...]:
    """Return sibling file paths imported through package-relative imports."""
    tree = parse_python_file(module_path, root=root)
    if tree is None:
        return ()
    return tuple(
        module_path.parent.joinpath(*module_name.split('.')).with_suffix('.py')
        for module_name in collect_relative_import_modules(tree)
    )
