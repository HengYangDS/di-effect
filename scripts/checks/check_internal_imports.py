"""Ensure internal di-effect imports match declared pyproject dependencies."""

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
from di_effect_tooling.repo.packages import iter_package_dirs as _iter_package_dirs
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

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
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                package = _module_to_package(alias.name)
                if package:
                    imported.add(package)
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                continue
            if not node.module:
                continue
            package = _module_to_package(node.module)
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    violations: List[Tuple[str, List[str]]] = []
    unused_deps: List[Tuple[str, List[str]]] = []

    for package_dir in _iter_package_dirs(root):
        package_name, missing, unused = _package_import_mismatches(package_dir)
        if not package_name:
            continue
        if missing:
            violations.append((package_name, missing))
        if unused:
            unused_deps.append((package_name, unused))

    if not violations:
        _print_unused_deps(unused_deps)
        emit_line('Internal import check passed.')
        return 0

    _print_violations(violations)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
