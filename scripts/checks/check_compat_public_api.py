"""Enforce direct public exports in compat capability modules."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.compat_public_api_policy import COMPAT_PUBLIC_API_TARGET_MODULES
from di_effect_tooling.repo.layout import COMPAT_PACKAGE
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TARGET_MODULES = set(COMPAT_PUBLIC_API_TARGET_MODULES)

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
        emit_check_failure_report(
            'Compat public exports',
            rows=[('Files', len({path.relative_to(root).as_posix() for path, _, _ in violations}))],
            issues=[
                '{0}:{1}: {2}'.format(path.relative_to(root).as_posix(), line_no, issue)
                for path, line_no, issue in violations
            ],
            hint='export public names directly; avoid private alias forwarding',
        )
        return 1

    emit_check_success('Compat public exports')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
