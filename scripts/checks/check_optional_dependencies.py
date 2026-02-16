"""Validate optional() usage against package optional-dependencies."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import parse_requirement_name
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(
    help='Check optional() usage matches optional-dependencies.',
    add_completion=False,
)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc


OPTIONAL_PATTERN = re.compile(r"(?:optional|require_optional)\(\s*['\"]([^'\"]+)['\"]")
IGNORE_UNUSED = {
    'di-effect-compat': {'immutables'},
}

# ============================================================================
# Helpers
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, '--verbose', help='Emit blank lines between packages.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(verbose=verbose)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


def load_pyproject(path: Path) -> Dict[str, object]:
    try:
        content = path.read_text(encoding='utf-8-sig')
        return tomllib.loads(content)
    except (OSError, TypeError, ValueError) as exc:
        raise ValueError(f'Failed to parse {path}: {exc}') from exc


def iter_packages(root: Path) -> Iterable[Path]:
    packages_dir = root / 'packages'
    for entry in sorted(packages_dir.iterdir()):
        if entry.is_dir():
            yield entry


def _project_name(pyproject: Dict[str, object]) -> str:
    project = pyproject.get('project')
    if not isinstance(project, dict):
        return ''
    name = project.get('name')
    return name if isinstance(name, str) else ''


def _optional_dep_table(pyproject: Dict[str, object], source: Path) -> Dict[str, object]:
    project = pyproject.get('project')
    if not isinstance(project, dict):
        return {}
    optional_deps = project.get('optional-dependencies') or {}
    if not isinstance(optional_deps, dict):
        raise TypeError(f'Invalid optional-dependencies in {source}')
    return optional_deps


def _iter_optional_deps(optional_deps: Dict[str, object], source: Path) -> Iterable[str]:
    for deps in optional_deps.values():
        if deps is None:
            continue
        if not isinstance(deps, list):
            raise TypeError(f'Invalid optional dependency list in {source}')
        for dep in deps:
            if not isinstance(dep, str):
                raise TypeError(f'Invalid dependency entry in {source}: {dep!r}')
            yield dep


def extract_optional_dependencies(
    pyproject: Dict[str, object],
    source: Path,
) -> Set[str]:
    project_name = _project_name(pyproject)
    optional_deps = _optional_dep_table(pyproject, source)
    names: Set[str] = set()
    for dep in _iter_optional_deps(optional_deps, source):
        if _is_self_extra(dep, project_name):
            continue
        name = parse_requirement_name(dep)
        if name:
            names.add(name)
    return names


def _is_self_extra(requirement: str, project_name: str) -> bool:
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def scan_optional_usage(src_dir: Path) -> Set[str]:
    names: Set[str] = set()
    for path in src_dir.rglob('*.py'):
        text = path.read_text(encoding='utf-8')
        names.update(match.lower() for match in OPTIONAL_PATTERN.findall(text))
    return names


def _run(args) -> int:
    root = repo_root()
    mismatches: List[Tuple[str, Set[str], Set[str]]] = []

    for package_dir in iter_packages(root):
        pyproject = package_dir / 'pyproject.toml'
        src_dir = package_dir / 'src'
        if not pyproject.exists() or not src_dir.exists():
            continue
        optional_deps = extract_optional_dependencies(load_pyproject(pyproject), pyproject)
        optional_usage = scan_optional_usage(src_dir)
        missing = optional_usage - optional_deps
        ignore_unused = IGNORE_UNUSED.get(package_dir.name, set())
        unused = {name for name in optional_deps - optional_usage if name not in ignore_unused}
        if missing or unused:
            mismatches.append((package_dir.name, missing, unused))

    if not mismatches:
        print('Optional dependency usage is consistent.')
        return 0

    for package_name, missing, unused in mismatches:
        print(f'[{package_name}]')
        if missing:
            print('  missing in optional-dependencies:', ', '.join(sorted(missing)))
        if unused:
            print('  unused optional-dependencies:', ', '.join(sorted(unused)))
        if args.verbose:
            print('')

    return 1


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
