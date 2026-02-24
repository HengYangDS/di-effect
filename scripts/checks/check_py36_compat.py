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

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _iter_python_files(root: Path) -> Iterable[Path]:
    return iter_repo_paths_by_suffix(root, suffixes=['.py'])


def _has_future_annotations(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module != '__future__':
            continue
        for alias in node.names:
            if alias.name == 'annotations':
                return True
    return False


def _check_syntax_py36(path: Path) -> Optional[str]:
    try:
        text = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        text = read_text(path, encoding='utf-8', errors='ignore')

    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return str(exc)

    if _has_future_annotations(tree):
        return 'from __future__ import annotations requires Python 3.7+'

    try:
        if sys.version_info >= (3, 8):
            ast.parse(text, filename=str(path), feature_version=6)
        else:
            ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return str(exc)
    return None


def _collect_targets(root: Path) -> List[Path]:
    targets: List[Path] = []
    targets.extend(package_src_paths(root))
    for extra in ('examples', 'tests', 'scripts'):
        path = root / extra
        if path.exists():
            targets.append(path)
    return targets


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    targets = _collect_targets(root)
    violations: List[Tuple[Path, str]] = []

    for target in targets:
        for path in _iter_python_files(target):
            message = _check_syntax_py36(path)
            if message:
                violations.append((path, message))

    if violations:
        emit_line('Python 3.6 compatibility issues found:')
        for path, message in violations:
            rel = path.relative_to(root)
            emit_line(f'- {rel}: {message}')
        return 1

    emit_line('Python 3.6 compatibility check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
