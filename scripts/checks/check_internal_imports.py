"""Ensure internal di-effect imports match declared pyproject dependencies."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import parse_requirement_name
from scripts._shared._script_utils import repo_root
from scripts._shared._toml import tomllib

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


def iter_packages(root: Path) -> Iterable[Path]:
    packages_dir = root / 'packages'
    for entry in sorted(packages_dir.iterdir()):
        if entry.is_dir():
            yield entry


def load_pyproject(path: Path) -> Dict[str, object]:
    content = path.read_text(encoding='utf-8-sig')
    return tomllib.loads(content)


def internal_deps(pyproject: Dict[str, object], project_name: str) -> Set[str]:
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


def module_to_package(module: str) -> Optional[str]:
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def _collect_imports_from_text(text: str, pattern: re.Pattern) -> Set[str]:
    """Internal helper for collect imports from text."""
    imported = {match.lower() for match in pattern.findall(text)}
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return imported
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                package = module_to_package(alias.name)
                if package:
                    imported.add(package)
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                continue
            if not node.module:
                continue
            package = module_to_package(node.module)
            if package:
                imported.add(package)
    return imported


def collect_internal_imports(src_dir: Path) -> Set[str]:
    imported: Set[str] = set()
    optional_pattern = re.compile(
        r"(?:optional|require_optional)\(\s*['\"](di-effect-[^'\"]+)['\"]"
    )
    for path in src_dir.rglob('*.py'):
        text = path.read_text(encoding='utf-8', errors='ignore')
        imported.update(_collect_imports_from_text(text, optional_pattern))
    return imported


def _package_import_mismatches(
    package_dir: Path,
) -> Tuple[Optional[str], List[str], List[str]]:
    """Internal helper for package import mismatches."""
    pyproject = package_dir / 'pyproject.toml'
    src_dir = package_dir / 'src'
    if not pyproject.exists() or not src_dir.exists():
        return None, [], []
    data = load_pyproject(pyproject)
    project = data.get('project', {})
    package_name = project.get('name')
    if not package_name:
        return None, [], []
    declared = internal_deps(data, package_name)
    imported = collect_internal_imports(src_dir)
    imported.discard(package_name)
    missing = sorted(dep for dep in imported if dep not in declared)
    unused = sorted(dep for dep in declared if dep not in imported)
    return package_name, missing, unused


def _print_unused_deps(unused_deps: List[Tuple[str, List[str]]]) -> None:
    """Internal helper for print unused deps."""
    if not unused_deps:
        return
    print('Internal dependency declarations include unused entries:')
    for package_name, unused in unused_deps:
        print(f'- {package_name}: {", ".join(unused)}')


def _print_violations(violations: List[Tuple[str, List[str]]]) -> None:
    """Internal helper for print violations."""
    print('Internal dependency declaration mismatches detected:', file=sys.stderr)
    for package_name, missing in violations:
        print(f'[{package_name}]', file=sys.stderr)
        if missing:
            print(f'  missing in pyproject: {", ".join(missing)}', file=sys.stderr)


def main() -> int:
    root = repo_root()
    violations: List[Tuple[str, List[str]]] = []
    unused_deps: List[Tuple[str, List[str]]] = []

    for package_dir in iter_packages(root):
        package_name, missing, unused = _package_import_mismatches(package_dir)
        if not package_name:
            continue
        if missing:
            violations.append((package_name, missing))
        if unused:
            unused_deps.append((package_name, unused))

    if not violations:
        _print_unused_deps(unused_deps)
        print('Internal import check passed.')
        return 0

    _print_violations(violations)
    return 1


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
