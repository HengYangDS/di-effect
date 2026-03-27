"""Validate module dependency contracts for same-assembly imports."""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from typing import List
from typing import Set

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.import_surface_analysis import module_name_for_path
from di_effect_tooling.repo.import_surface_analysis import package_name_for_module
from di_effect_tooling.repo.import_surface_analysis import resolve_module_file
from di_effect_tooling.repo.module_dependency_contracts_policy import (
    MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID,
)
from di_effect_tooling.repo.module_dependency_contracts_policy import MODULE_DEPENDENCY_SCOPE_ROWS
from di_effect_tooling.repo.module_scope_analysis import best_module_scope_for_relpath
from di_effect_tooling.repo.module_scope_analysis import iter_scope_python_files
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_ORDERED_SCOPE_ROWS = MODULE_DEPENDENCY_SCOPE_ROWS
_ALLOWED_TARGET_IDS_BY_SCOPE_ID = {
    scope_id: set(target_ids)
    for scope_id, target_ids in MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID.items()
}

# ============================================================================
# Helpers
# ============================================================================


def _scope_for_relpath(rel_path: str):
    """Return the best matching governed module scope for one repo-relative path."""
    return best_module_scope_for_relpath(rel_path, _ORDERED_SCOPE_ROWS)


def _collect_module_scope_violations(root: Path) -> List[str]:
    """Collect same-assembly module dependency contract violations."""
    violations: Set[str] = set()
    for path in iter_scope_python_files(root, _ORDERED_SCOPE_ROWS):
        rel = path.relative_to(root).as_posix()
        source_scope = _scope_for_relpath(rel)
        if source_scope is None:
            continue
        source_module = module_name_for_path(root, path)
        if source_module is None:
            violations.add(
                '{0}:1: source module name could not be resolved; check owned path coverage'.format(
                    rel
                )
            )
            continue
        source_assembly = package_name_for_module(source_module)
        if source_assembly != source_scope.assembly:
            violations.add(
                (
                    '{0}:1: source assembly mismatch for "{1}"; expected {2} from '
                    'module dependency contracts'
                ).format(
                    rel,
                    source_module,
                    source_scope.assembly,
                )
            )
            continue
        allowed_target_ids = _ALLOWED_TARGET_IDS_BY_SCOPE_ID.get(source_scope.module_scope_id)
        if allowed_target_ids is None:
            violations.add(
                (
                    '{0}:1: allowed dependency contract is missing for "{1}"; '
                    'update module_dependency_contracts.toml [module_scope]'
                ).format(
                    rel,
                    source_scope.module_scope_id,
                )
            )
            continue
        text = read_text(path, encoding='utf-8', errors='ignore')
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for target in iter_import_targets(tree):
            target_file = resolve_module_file(root, target.module)
            if target_file is None:
                continue
            target_module = module_name_for_path(root, target_file) or target.module
            target_assembly = package_name_for_module(target_module)
            if target_assembly != source_scope.assembly:
                continue
            target_rel = target_file.relative_to(root).as_posix()
            target_scope = _scope_for_relpath(target_rel)
            if target_scope is None:
                violations.add(
                    (
                        '{0}:{1}: target module scope is undefined for "{2}" in {3}; '
                        'update module_dependency_contracts.toml [module_scope]'
                    ).format(
                        rel,
                        target.lineno,
                        target_module,
                        source_scope.assembly,
                    )
                )
                continue
            if target_scope.module_scope_id == source_scope.module_scope_id:
                continue
            if target_scope.module_scope_id in allowed_target_ids:
                continue
            violations.add(
                (
                    '{0}:{1}: module dependency contract violation for "{2}" ({3}): '
                    '{4} ({5}) via {6}'
                ).format(
                    rel,
                    target.lineno,
                    source_scope.module_scope,
                    source_scope.module_scope_id,
                    target_scope.module_scope,
                    target_scope.module_scope_id,
                    target_module,
                )
            )
    return sorted(violations)


def _print_violations(violations: List[str]) -> None:
    """Print module dependency contract violations."""
    if not violations:
        return
    emit_line('Module dependency contract violations detected:', file=sys.stderr)
    for entry in violations:
        emit_line(f'- {entry}', file=sys.stderr)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    violations = _collect_module_scope_violations(root)
    if not violations:
        emit_line('Module dependency contract check passed.')
        return 0
    _print_violations(violations)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
