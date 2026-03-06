"""Validate internal dependency declarations and five-layer import boundaries."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.internal_imports_policy import (
    INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES,
)
from di_effect_tooling.repo.internal_imports_policy import INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES
from di_effect_tooling.repo.internal_imports_policy import (
    INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES,
)
from di_effect_tooling.repo.internal_imports_policy import INTERNAL_IMPORTS_SCAN_ROOTS
from di_effect_tooling.repo.packages import iter_package_dirs as _iter_package_dirs
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.python_ast_scan import iter_top_level_symbol_definitions
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_LAYERING_SCAN_ROOTS = INTERNAL_IMPORTS_SCAN_ROOTS
_LAYERING_ALLOWED_PATH_PREFIXES = INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES
_LAYER4_INTERNAL_PREFIXES = INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES
_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES = INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES

# ============================================================================
# Helpers
# ============================================================================


def _internal_deps(pyproject: Dict[str, object], project_name: str) -> Set[str]:
    """Internal deps."""
    project = pyproject.get('project')
    if not isinstance(project, dict):
        return set()
    deps = list(project.get('dependencies', []) or [])
    optional = project.get('optional-dependencies', {}) or {}
    for entries in optional.values():
        deps.extend(entries or [])
    internal: Set[str] = set()
    for dep in deps:
        if not isinstance(dep, str):
            continue
        if _is_self_extra(dep, project_name):
            continue
        name = parse_requirement_name(dep)
        if name and name.startswith('di-effect-'):
            internal.add(name)
    return internal


def _is_self_extra(requirement: str, project_name: str) -> bool:
    """Return whether self extra."""
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _module_to_package(module: str) -> Optional[str]:
    """Module to package."""
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def _collect_imports_from_text(text: str, pattern: re.Pattern) -> Set[str]:
    """Return collect imports from text."""
    imported = {match.lower() for match in pattern.findall(text)}
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return imported
    for target in iter_import_targets(tree):
        package = _module_to_package(target.module)
        if package:
            imported.add(package)
    return imported


def _collect_internal_imports(src_dir: Path) -> Set[str]:
    """Collect internal imports."""
    imported: Set[str] = set()
    optional_pattern = re.compile(
        r"(?:optional|require_optional)\(\s*['\"](di-effect-[^'\"]+)['\"]"
    )
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        imported.update(_collect_imports_from_text(text, optional_pattern))
    return imported


def _package_import_mismatches(
    package_dir: Path,
) -> Tuple[Optional[str], List[str], List[str]]:
    """Return package import mismatches."""
    pyproject = package_dir / 'pyproject.toml'
    src_dir = package_dir / 'src'
    if not pyproject.exists() or not src_dir.exists():
        return None, [], []
    data = load_pyproject(pyproject)
    project = data.get('project', {})
    package_name = project.get('name')
    if not package_name:
        return None, [], []
    declared = _internal_deps(data, package_name)
    imported = _collect_internal_imports(src_dir)
    imported.discard(package_name)
    missing = sorted(dep for dep in imported if dep not in declared)
    unused = sorted(dep for dep in declared if dep not in imported)
    return package_name, missing, unused


def _print_unused_deps(unused_deps: List[Tuple[str, List[str]]]) -> None:
    """Return print unused deps."""
    if not unused_deps:
        return
    emit_line('Internal dependency declarations include unused entries:')
    for package_name, unused in unused_deps:
        emit_line(f'- {package_name}: {", ".join(unused)}')


def _print_violations(violations: List[Tuple[str, List[str]]]) -> None:
    """Return print violations."""
    emit_line('Internal dependency declaration mismatches detected:', file=sys.stderr)
    for package_name, missing in violations:
        emit_line(f'[{package_name}]', file=sys.stderr)
        if missing:
            emit_line(f'  missing in pyproject: {", ".join(missing)}', file=sys.stderr)


def _iter_layering_files(root: Path):
    """Iterate files scanned by layering guardrails."""
    for rel in _LAYERING_SCAN_ROOTS:
        base = root / rel
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=['.py']):
            yield path


def _module_internal_prefix(module: str) -> Optional[str]:
    """Return matched internal module prefix."""
    for prefix in _LAYER4_INTERNAL_PREFIXES:
        if module == prefix or module.startswith(prefix + '.'):
            return prefix
    return None


def _is_layering_allowed(path: Path, root: Path) -> bool:
    """Return whether path is exempt from layering guardrails."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return any(rel.startswith(prefix) for prefix in _LAYERING_ALLOWED_PATH_PREFIXES)


def _collect_layering_violations(root: Path) -> List[str]:
    """Collect five-layer architecture violations outside core internals."""
    violations: List[str] = []
    for path in _iter_layering_files(root):
        if _is_layering_allowed(path, root):
            continue
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8', errors='ignore')
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for target in iter_import_targets(tree):
            matched = _module_internal_prefix(target.module)
            if matched is None:
                continue
            violations.append(
                '{0}:{1}: import of Layer-4 internal module is forbidden outside core: {2}'.format(
                    rel,
                    target.lineno,
                    target.module,
                )
            )
        for symbol in iter_top_level_symbol_definitions(tree):
            if symbol.name not in _FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES:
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


def _print_layering_violations(violations: List[str]) -> None:
    """Print layering violations."""
    if not violations:
        return
    emit_line('Five-layer architecture boundary violations detected:', file=sys.stderr)
    for entry in violations:
        emit_line(f'- {entry}', file=sys.stderr)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    violations: List[Tuple[str, List[str]]] = []
    unused_deps: List[Tuple[str, List[str]]] = []
    layering_violations = _collect_layering_violations(root)

    for package_dir in _iter_package_dirs(root):
        package_name, missing, unused = _package_import_mismatches(package_dir)
        if not package_name:
            continue
        if missing:
            violations.append((package_name, missing))
        if unused:
            unused_deps.append((package_name, unused))

    if not violations and not layering_violations:
        _print_unused_deps(unused_deps)
        emit_line('Internal import check passed.')
        return 0

    if violations:
        _print_violations(violations)
    _print_layering_violations(layering_violations)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
