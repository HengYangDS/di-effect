"""Package ``__init__`` boundary inspection helpers.

Responsibility: evaluate one package ``__init__`` module against tracked boundary rules.
Usage: import from package-owned scans and focused policy checks.
Boundary: pure AST inspection only; no git diff resolution or CLI reporting.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.package.boundaries.init.messages import DOCSTRING_ONLY_MESSAGE
from di_effect_tooling.repo.package.boundaries.init.policy import (
    load_package_init_boundaries_policy,
)
from di_effect_tooling.repo.python_ast.patterns import is_docstring_expr

# ============================================================================
# Public API
# ============================================================================


def is_package_init_boundary_exempt(rel_path: str) -> bool:
    """Return whether one repo-relative init path is exempt from boundary-only rules."""
    policy = load_package_init_boundaries_policy()
    candidate = Path(rel_path)
    return any(candidate.match(pattern) or rel_path == pattern for pattern in policy.exempt_paths)


def scan_package_init_text(
    text: str,
    *,
    filename: str = '<string>',
) -> List[Tuple[int, str]]:
    """Return package-init boundary issues for one source string."""
    tree = ast.parse(text, filename=filename)
    body = list(tree.body)
    if not body:
        return []
    if not is_docstring_expr(body[0]):
        return [(line_no, DOCSTRING_ONLY_MESSAGE) for line_no in _statement_lines(body)]
    return [(line_no, DOCSTRING_ONLY_MESSAGE) for line_no in _runtime_statement_lines(body)]


def scan_package_init_path(path: Path) -> List[Tuple[int, str]]:
    """Return package-init boundary issues for one file path."""
    return scan_package_init_text(
        _read_python_text(path),
        filename=str(path),
    )


def boundary_only_package_init_text(
    text: str,
    *,
    filename: str = '<string>',
) -> bool:
    """Return whether one package init stays declaration-only under current policy."""
    try:
        issues = scan_package_init_text(
            text,
            filename=filename,
        )
    except SyntaxError:
        return False
    return not issues


def boundary_only_package_init_path(path: Path) -> bool:
    """Return whether one package init file stays declaration-only under current policy."""
    return boundary_only_package_init_text(
        _read_python_text(path),
        filename=str(path),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _read_python_text(path: Path) -> str:
    try:
        return read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        return read_text(path, encoding='utf-8', errors='ignore')


def _runtime_statement_lines(body: List[ast.stmt]) -> List[int]:
    body = body[1:]
    return _statement_lines(body)


def _statement_lines(body: List[ast.stmt]) -> List[int]:
    return sorted({int(getattr(node, 'lineno', 1)) for node in body})
