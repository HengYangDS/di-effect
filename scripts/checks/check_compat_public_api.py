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

# ============================================================================
# Bootstrap
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Local Imports
# ============================================================================

from scripts._shared._script_utils import repo_root  # noqa: E402

# ============================================================================
# Configuration
# ============================================================================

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
    base = root / 'packages' / 'di-effect-compat' / 'src' / 'di_effect_compat'
    for name in sorted(TARGET_MODULES):
        path = base / name
        if path.exists():
            yield path


def _alias_violations(tree: ast.Module) -> List[Tuple[int, str]]:
    issues: List[Tuple[int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                asname = alias.asname or ''
                if asname.startswith('_'):
                    issues.append((node.lineno, f'private import alias "{asname}"'))
    return issues


def _reexport_violations(tree: ast.Module) -> List[Tuple[int, str]]:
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
                issues.append((node.lineno, f'public re-export from private "{source}"'))
    return issues


def _scan(path: Path) -> List[Tuple[int, str]]:
    content = path.read_text(encoding='utf-8')
    tree = ast.parse(content, filename=str(path))
    issues = []
    issues.extend(_alias_violations(tree))
    issues.extend(_reexport_violations(tree))
    return issues


def main() -> int:
    root = repo_root()
    violations: List[Tuple[Path, int, str]] = []

    for path in _iter_targets(root):
        for line_no, issue in _scan(path):
            violations.append((path, line_no, issue))

    if violations:
        print('Compat public export violations detected:', file=sys.stderr)
        for path, line_no, issue in violations:
            rel = path.relative_to(root)
            print(f'- {rel}:{line_no}: {issue}', file=sys.stderr)
        print('Export public names directly; avoid private alias re-exports.', file=sys.stderr)
        return 1

    print('Compat public export check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
