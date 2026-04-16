"""Check that scripts use canonical package metadata helpers only."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Set

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Package metadata helper usage'
SCRIPTS_ROOT = Path('scripts')
DISALLOWED_HELPER_IMPORTS = {
    'di_effect_tooling.packaging.pyproject_io': {
        'load_pyproject',
    },
    'di_effect_tooling.repo.package_catalog': {
        'collect_package_records',
        'collect_package_records_strict',
        'resolve_package_records',
    },
}
HELPER_HINT = (
    'replace direct package metadata access with repo-owned helpers such as '
    'di_effect_tooling.cli.package_metadata_runtime, '
    'di_effect_tooling.repo.dev_requirements, '
    'di_effect_tooling.repo.optional_requirement_groups, '
    'di_effect_tooling.repo.test_runtime_policy, or '
    'di_effect_tooling.repo.ruff_policy'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_script_paths(root: Path) -> Iterable[Path]:
    """Yield tracked Python script paths."""
    scripts_root = root / SCRIPTS_ROOT
    if not scripts_root.is_dir():
        return ()
    return sorted(scripts_root.rglob('*.py'))


def _is_load_pyproject_call(node: ast.AST) -> bool:
    """Return whether the node is a load_pyproject() call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == 'load_pyproject'
    if isinstance(func, ast.Attribute):
        return func.attr == 'load_pyproject'
    return False


def _is_tolerant_package_catalog_call(node: ast.AST) -> bool:
    """Return whether the node is a collect_package_records() call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == 'collect_package_records'
    if isinstance(func, ast.Attribute):
        return func.attr == 'collect_package_records'
    return False


def _is_strict_package_catalog_call(node: ast.AST) -> bool:
    """Return whether the node is a collect_package_records_strict() call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == 'collect_package_records_strict'
    if isinstance(func, ast.Attribute):
        return func.attr == 'collect_package_records_strict'
    return False


def _is_package_record_resolution_call(node: ast.AST) -> bool:
    """Return whether the node is a resolve_package_records() call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == 'resolve_package_records'
    if isinstance(func, ast.Attribute):
        return func.attr == 'resolve_package_records'
    return False


def _direct_call_name(node: ast.AST) -> str:
    """Return the direct call name for ast.Name calls only."""
    if not isinstance(node, ast.Call):
        return ''
    func = node.func
    if not isinstance(func, ast.Name):
        return ''
    return str(func.id or '').strip()


def _disallowed_imported_helper_names(tree: ast.AST) -> Set[str]:
    """Return local helper names already covered by direct import findings."""
    imported_names = set()  # type: Set[str]
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if not module_name:
            continue
        disallowed_names = DISALLOWED_HELPER_IMPORTS.get(module_name)
        if disallowed_names is None:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name == '*':
                imported_names.update(disallowed_names)
                continue
            if imported_name not in disallowed_names:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                imported_names.add(local_name)
    return imported_names


def _iter_disallowed_helper_import_issues(tree: ast.AST, rel_path: str) -> Iterable[str]:
    """Yield direct helper-import issues from disallowed metadata modules."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if not module_name:
            continue
        disallowed_names = DISALLOWED_HELPER_IMPORTS.get(module_name)
        if disallowed_names is None:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name == '*':
                yield (
                    '{0}:{1}: wildcard import from {2} hides disallowed package metadata helpers'
                ).format(rel_path, node.lineno, module_name)
                continue
            if imported_name not in disallowed_names:
                continue
            yield ('{0}:{1}: direct helper import from {2}: {3}').format(
                rel_path,
                node.lineno,
                module_name,
                imported_name,
            )


def _collect_issues(root: Path) -> List[str]:
    """Collect direct package metadata helper-usage issues from scripts."""
    issues: List[str] = []
    for path in _iter_script_paths(root):
        rel_path = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(read_text(path, encoding='utf-8'), filename=rel_path)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path}: parse error: {exc}')
            continue
        imported_helper_names = _disallowed_imported_helper_names(tree)
        issues.extend(_iter_disallowed_helper_import_issues(tree, rel_path))
        for node in ast.walk(tree):
            direct_call_name = _direct_call_name(node)
            if _is_load_pyproject_call(node):
                if direct_call_name in imported_helper_names:
                    continue
                issues.append(
                    '{0}:{1}: direct pyproject load via load_pyproject'.format(
                        rel_path,
                        node.lineno,
                    )
                )
                continue
            if _is_tolerant_package_catalog_call(node):
                if direct_call_name in imported_helper_names:
                    continue
                issues.append(
                    '{0}:{1}: tolerant package catalog access via collect_package_records'.format(
                        rel_path,
                        node.lineno,
                    )
                )
                continue
            if _is_strict_package_catalog_call(node):
                if direct_call_name in imported_helper_names:
                    continue
                issues.append(
                    '{0}:{1}: direct strict package catalog access via collect_package_records_strict'.format(
                        rel_path,
                        node.lineno,
                    )
                )
                continue
            if _is_package_record_resolution_call(node):
                if direct_call_name in imported_helper_names:
                    continue
                issues.append(
                    '{0}:{1}: direct package record resolution via resolve_package_records'.format(
                        rel_path,
                        node.lineno,
                    )
                )
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(
            CHECK_TITLE,
            issues=issues,
            hint=HELPER_HINT,
        )
        return 1
    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
