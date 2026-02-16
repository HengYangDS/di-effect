"""Check Python 3.6 compatibility for source and example code."""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def iter_python_files(root: Path) -> Iterable[Path]:
    for path in root.rglob('*.py'):
        yield path


def has_future_annotations(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module != '__future__':
            continue
        for alias in node.names:
            if alias.name == 'annotations':
                return True
    return False


def check_syntax_py36(path: Path) -> Optional[str]:
    try:
        text = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        text = path.read_text(encoding='utf-8', errors='ignore')

    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return str(exc)

    if has_future_annotations(tree):
        return 'from __future__ import annotations requires Python 3.7+'

    try:
        if sys.version_info >= (3, 8):
            ast.parse(text, filename=str(path), feature_version=6)
        else:
            ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return str(exc)
    return None


def collect_targets(root: Path) -> List[Path]:
    targets: List[Path] = []
    targets.extend(package_src_paths(root))
    for extra in ('examples', 'tests', 'scripts'):
        path = root / extra
        if path.exists():
            targets.append(path)
    return targets


def main() -> int:
    root = repo_root()
    targets = collect_targets(root)
    violations: List[Tuple[Path, str]] = []

    for target in targets:
        for path in iter_python_files(target):
            message = check_syntax_py36(path)
            if message:
                violations.append((path, message))

    if violations:
        print('Python 3.6 compatibility issues found:')
        for path, message in violations:
            rel = path.relative_to(root)
            print(f'- {rel}: {message}')
        return 1

    print('Python 3.6 compatibility check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
