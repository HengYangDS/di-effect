"""Validate typed import boundary contracts and core internal boundary rules."""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import IMPORT_BOUNDARY_SCAN_ROOTS
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS,
)
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.python_ast_scan import iter_top_level_symbol_definitions
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_SCAN_ROOTS = IMPORT_BOUNDARY_SCAN_ROOTS
_EXEMPT_PATH_PREFIXES = IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES
_FORBIDDEN_INTERNAL_PREFIXES = IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES
_FORBIDDEN_CORE_PRIMITIVES = IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
_ORDERED_SOURCE_SCOPE_ROWS = sorted(
    IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS,
    key=lambda row: len(row.path_prefix),
    reverse=True,
)
_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX = {
    path_prefix: set(packages)
    for path_prefix, packages in IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX.items()
}

# ============================================================================
# Helpers
# ============================================================================


def _iter_boundary_files(root: Path):
    """Iterate repository files scanned by the import-boundary guard."""
    for rel in _SCAN_ROOTS:
        base = root / rel
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=['.py']):
            yield path


def _module_to_package(module: str) -> Optional[str]:
    """Return internal package name for module, if any."""
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def _module_internal_prefix(module: str) -> Optional[str]:
    """Return matched forbidden internal module prefix, if any."""
    for prefix in _FORBIDDEN_INTERNAL_PREFIXES:
        if module == prefix or module.startswith(prefix + '.'):
            return prefix
    return None


def _is_exempt_path(path: Path, root: Path) -> bool:
    """Return whether a file path is exempt from core-internal boundary checks."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return any(rel.startswith(prefix) for prefix in _EXEMPT_PATH_PREFIXES)


def _source_scope_for_relpath(rel_path: str):
    """Return the best matching non-package source scope row for a repo-relative path."""
    for row in _ORDERED_SOURCE_SCOPE_ROWS:
        if rel_path.startswith(row.path_prefix):
            return row
    return None


def _collect_internal_module_boundary_violations(root: Path) -> List[str]:
    """Collect forbidden core-internal imports and primitive shadowing violations."""
    violations: List[str] = []
    for path in _iter_boundary_files(root):
        if _is_exempt_path(path, root):
            continue
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8', errors='ignore')
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for target in iter_import_targets(tree):
            if _module_internal_prefix(target.module) is None:
                continue
            violations.append(
                '{0}:{1}: forbidden core-internal module import outside exempt boundary: {2}'.format(
                    rel,
                    target.lineno,
                    target.module,
                )
            )
        for symbol in iter_top_level_symbol_definitions(tree):
            if symbol.name not in _FORBIDDEN_CORE_PRIMITIVES:
                continue
            violations.append(
                '{0}:{1}: {2} "{3}" shadows core primitive; reuse di_effect_core abstraction'.format(
                    rel,
                    symbol.lineno,
                    symbol.kind,
                    symbol.name,
                )
            )
    return violations


def _collect_source_scope_violations(root: Path) -> List[str]:
    """Collect non-package import-boundary contract violations."""
    violations: List[str] = []
    for path in _iter_boundary_files(root):
        rel = path.relative_to(root).as_posix()
        if rel.startswith('packages/'):
            continue
        text = read_text(path, encoding='utf-8', errors='ignore')
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        source_scope = _source_scope_for_relpath(rel)
        missing_scope_reported = False
        for target in iter_import_targets(tree):
            target_package = _module_to_package(target.module)
            if target_package is None:
                continue
            if source_scope is None:
                if not missing_scope_reported:
                    violations.append(
                        '{0}:1: source scope is undefined; update import_boundary_contracts.toml [source_scope]'.format(
                            rel
                        )
                    )
                    missing_scope_reported = True
                continue
            allowed_packages = _ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX.get(source_scope.path_prefix)
            if allowed_packages is None:
                violations.append(
                    (
                        '{0}:1: allowed target contract is missing for "{1}"; '
                        'update import_boundary_contracts.toml [source_scope]'
                    ).format(
                        rel,
                        source_scope.path_prefix,
                    )
                )
                break
            if target_package in allowed_packages:
                continue
            violations.append(
                ('{0}:{1}: import boundary contract violation for "{2}" ({3}): {4} via {5}').format(
                    rel,
                    target.lineno,
                    source_scope.path_prefix,
                    source_scope.source_scope_id,
                    target_package,
                    target.module,
                )
            )
    return violations


def _print_violations(header: str, violations: List[str]) -> None:
    """Print one class of import-boundary violations."""
    if not violations:
        return
    emit_line(header, file=sys.stderr)
    for entry in violations:
        emit_line(f'- {entry}', file=sys.stderr)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    internal_boundary_violations = _collect_internal_module_boundary_violations(root)
    source_scope_violations = _collect_source_scope_violations(root)

    if not internal_boundary_violations and not source_scope_violations:
        emit_line('Import boundary contract check passed.')
        return 0

    _print_violations(
        'Core internal boundary violations detected:',
        internal_boundary_violations,
    )
    _print_violations(
        'Import boundary contract violations detected:',
        source_scope_violations,
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
