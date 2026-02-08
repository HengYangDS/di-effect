"""Check dependency version consistency across package pyprojects."""

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import parse_requirement_name  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402

try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc

try:
    from packaging.requirements import InvalidRequirement
    from packaging.requirements import Requirement
except ImportError as exc:  # pragma: no cover - optional in minimal envs
    raise SystemExit('packaging is required to validate dependency specifiers') from exc


Entry = Tuple[str, str]
MIN_VERSION_OPERATORS = {'>=', '>', '==', '~=', '==='}


def load_pyproject(path: Path) -> Dict[str, object]:
    content = path.read_text(encoding='utf-8-sig')
    return tomllib.loads(content)


def iter_package_pyprojects(root: Path) -> Iterable[Path]:
    packages_dir = root / 'packages'
    yield from sorted(packages_dir.glob('*/pyproject.toml'))


def collect_internal_packages(root: Path) -> Set[str]:
    internal: Set[str] = set()
    for pyproject in iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str) and name:
            internal.add(name.lower())
    return internal


def iter_requirements(project: Dict[str, object]) -> Iterable[str]:
    dependencies = project.get('dependencies') or []
    if isinstance(dependencies, list):
        for dep in dependencies:
            if isinstance(dep, str):
                yield dep
    optional = project.get('optional-dependencies') or {}
    if isinstance(optional, dict):
        for deps in optional.values():
            if not deps:
                continue
            if not isinstance(deps, list):
                continue
            for dep in deps:
                if isinstance(dep, str):
                    yield dep


def parse_requirement(requirement: str) -> Tuple[Optional[str], Optional[str], str]:
    base, sep, marker = requirement.partition(';')
    base = base.strip()
    marker = ' '.join(marker.split()) if sep else None
    name = parse_requirement_name(requirement)
    if not name:
        return None, marker, base

    lower = base.lower()
    rest = base
    if lower.startswith(name):
        rest = base[len(name) :]
        if rest.startswith('['):
            end = rest.find(']')
            if end != -1:
                rest = rest[end + 1 :]
    spec = rest.strip()
    return name, marker, spec


def is_self_extra(requirement: str, project_name: str) -> bool:
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def has_min_version(requirement: Requirement) -> bool:
    if requirement.url:
        return True
    if not requirement.specifier:
        return False
    return any(spec.operator in MIN_VERSION_OPERATORS for spec in requirement.specifier)


def main() -> int:
    root = repo_root()
    seen: Dict[Tuple[str, Optional[str]], Dict[str, List[Entry]]] = {}
    internal = collect_internal_packages(root)
    missing_min_versions: List[str] = []
    invalid_requirements: List[str] = []

    for pyproject in iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        package_name = project.get('name')
        if not isinstance(package_name, str):
            continue
        for requirement in iter_requirements(project):
            if is_self_extra(requirement, package_name):
                continue
            req_name = parse_requirement_name(requirement)
            if req_name and req_name.lower() in internal:
                continue
            try:
                parsed = Requirement(requirement)
            except InvalidRequirement:
                invalid_requirements.append(f'{package_name}: {requirement}')
            else:
                if not has_min_version(parsed):
                    missing_min_versions.append(f'{package_name}: {requirement}')
            name, marker, spec = parse_requirement(requirement)
            if not name:
                continue
            key = (name, marker)
            seen.setdefault(key, {}).setdefault(spec, []).append((package_name, requirement))

    conflicts = {key: specs for key, specs in seen.items() if len(specs) > 1}
    if conflicts:
        print('Dependency version mismatches detected:')
        for (name, marker), specs in sorted(conflicts.items()):
            marker_label = marker if marker else 'no marker'
            print(f'- {name} ({marker_label})')
            for spec, entries in sorted(specs.items()):
                spec_label = spec or '<none>'
                print(f'  spec {spec_label}:')
                for package_name, requirement in entries:
                    print(f'    - {package_name}: {requirement}')
        print('')

    if invalid_requirements:
        print('Invalid dependency entries detected:')
        for entry in sorted(invalid_requirements):
            print(f'- {entry}')
        print('')

    if missing_min_versions:
        print('Dependencies missing minimum versions:')
        for entry in sorted(missing_min_versions):
            print(f'- {entry}')
        print('')

    if conflicts or invalid_requirements or missing_min_versions:
        return 1

    print('Dependency consistency check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
