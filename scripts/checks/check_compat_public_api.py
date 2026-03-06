"""Enforce direct public exports in compat capability modules."""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import COMPAT_PACKAGE
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

TARGET_MODULES = {
    'cache.py',
    'contextlib.py',
    'dispatch.py',
    'metadata.py',
    'resources.py',
    'toml.py',
    'zoneinfo.py',
}

# ============================================================================
# Helpers
# ============================================================================


def _iter_targets(root: Path) -> Iterable[Path]:
    """Return iter targets."""
    base = package_module_path(COMPAT_PACKAGE, root)
    for name in sorted(TARGET_MODULES):
        path = base / name
        if path.exists():
            yield path


def _alias_violations(tree: ast.Module) -> List[Tuple[int, str]]:
    """Return alias violations."""
    issues: List[Tuple[int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                asname = alias.asname or ''
                if asname.startswith('_'):
                    issues.append((node.lineno, f'private import alias "{asname}"'))
    return issues


def _forwarding_violations(tree: ast.Module) -> List[Tuple[int, str]]:
    """Return export-forwarding violations."""
    issues: List[Tuple[int, str]] = []
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not isinstance(node.value, ast.Name):
            continue
        source = node.value.id
        if not source.startswith('_'):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and not target.id.startswith('_'):
                issues.append((node.lineno, f'public forwarding import from private "{source}"'))
    return issues


def _scan(path: Path) -> List[Tuple[int, str]]:
    """Return scan."""
    content = read_text(path, encoding='utf-8')
    tree = ast.parse(content, filename=str(path))
    issues = []
    issues.extend(_alias_violations(tree))
    issues.extend(_forwarding_violations(tree))
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the compat public export check."""
    root = repo_root()
    violations: List[Tuple[Path, int, str]] = []

    for path in _iter_targets(root):
        for line_no, issue in _scan(path):
            violations.append((path, line_no, issue))

    if violations:
        emit_line('Compat public export violations detected:', file=sys.stderr)
        for path, line_no, issue in violations:
            rel = path.relative_to(root)
            emit_line(f'- {rel}:{line_no}: {issue}', file=sys.stderr)
        emit_line('Export public names directly; avoid private alias forwarding.', file=sys.stderr)
        return 1

    emit_line('Compat public export check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
