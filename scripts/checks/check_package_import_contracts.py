"""Validate package import declarations against package metadata and assembly contracts."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES,
)
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import iter_package_dirs as _iter_package_dirs
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_ALLOWED_INTERNAL_DEPENDENCIES = {
    assembly: set(dependencies)
    for assembly, dependencies in ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES.items()
}

# ============================================================================
# Helpers
# ============================================================================


def _internal_deps(pyproject: Dict[str, object], project_name: str) -> Set[str]:
    """Collect declared internal package dependencies from project metadata."""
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
    """Return whether one dependency string refers to the package's own extra."""
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _module_to_package(module: str) -> Optional[str]:
    """Return internal package name for module, if any."""
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def _collect_imports_from_text(text: str, pattern: Pattern[str]) -> Set[str]:
    """Return imported internal package names from one source file."""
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
    """Collect internal package imports under one package source tree."""
    imported: Set[str] = set()
    optional_pattern = re.compile(
        r"""(?:optional|require_optional)\(\s*['"](di-effect-[^'"]+)['"]"""
    )
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        imported.update(_collect_imports_from_text(text, optional_pattern))
    return imported


def _package_import_contract_report(
    package_dir: Path,
) -> Tuple[Optional[str], List[str], List[str], List[str], bool]:
    """Return package import contract findings for one package."""
    pyproject = package_dir / 'pyproject.toml'
    src_dir = package_dir / 'src'
    if not pyproject.exists() or not src_dir.exists():
        return None, [], [], [], False
    data = load_pyproject(pyproject)
    project = data.get('project', {})
    package_name = project.get('name')
    if not package_name:
        return None, [], [], [], False
    declared = _internal_deps(data, package_name)
    imported = _collect_internal_imports(src_dir)
    imported.discard(package_name)

    allowed = _ALLOWED_INTERNAL_DEPENDENCIES.get(package_name)
    missing = sorted(dep for dep in imported if dep not in declared)
    unexpected = [] if allowed is None else sorted(dep for dep in imported if dep not in allowed)
    unused = sorted(dep for dep in declared if dep not in imported)
    return package_name, missing, unexpected, unused, allowed is None


def _missing_contract_issues(missing_contracts: List[str]) -> List[str]:
    """Return failure issues for missing assembly dependency contract rows."""
    return [
        'missing assembly dependency contract row: {0}'.format(package_name)
        for package_name in sorted(missing_contracts)
    ]


def _violation_issues(
    violations: List[Tuple[str, List[str], List[str]]],
) -> List[str]:
    """Return flattened failure issues for package import contract violations."""
    issues: List[str] = []
    for package_name, missing, unexpected in violations:
        if missing:
            issues.append('{0}: missing declarations: {1}'.format(package_name, ', '.join(missing)))
        if unexpected:
            issues.append(
                '{0}: imported packages not allowed by assembly dependency contracts: {1}'.format(
                    package_name,
                    ', '.join(unexpected),
                )
            )
    return issues


def _unused_dependency_notice(unused_deps: List[Tuple[str, List[str]]]) -> Optional[str]:
    """Return one compact notice for unused declared internal dependencies."""
    if not unused_deps:
        return None
    items = [
        '{0} -> {1}'.format(package_name, ', '.join(unused)) for package_name, unused in unused_deps
    ]
    return 'unused declared internal dependencies: {0}'.format('; '.join(items))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    violations: List[Tuple[str, List[str], List[str]]] = []
    unused_deps: List[Tuple[str, List[str]]] = []
    missing_contracts: List[str] = []

    for package_dir in _iter_package_dirs(root):
        package_name, missing, unexpected, unused, missing_contract = (
            _package_import_contract_report(package_dir)
        )
        if not package_name:
            continue
        if missing_contract:
            missing_contracts.append(package_name)
            continue
        if missing or unexpected:
            violations.append((package_name, missing, unexpected))
        if unused:
            unused_deps.append((package_name, unused))

    if missing_contracts:
        emit_check_failure_report(
            'Package import contract',
            issues=_missing_contract_issues(missing_contracts),
        )
        return 1

    if violations:
        emit_check_failure_report(
            'Package import contract',
            issues=_violation_issues(violations),
        )
        return 1

    notice = _unused_dependency_notice(unused_deps)
    if notice:
        emit_check_notice('Package import contract', notice=notice)
    emit_check_success('Package import contract')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
