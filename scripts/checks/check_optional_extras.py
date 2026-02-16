"""Validate optional dependency groups for SSOT/MECE."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import parse_requirement_name
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Validate optional-dependencies groups for SSOT/MECE.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

EXCLUDED_PARTS = {
    '.git',
    '.mypy_cache',
    '.pytest_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'build',
    'dist',
    'htmlcov',
    'node_modules',
    'venv',
    'var',
}


try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc

# ============================================================================
# Helpers
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    root: Optional[str] = typer.Option(
        None, '--root', help='Repo root to scan (default: auto-detect).'
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(root=root)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


def iter_pyprojects(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob('pyproject.toml')):
        rel_parts = path.relative_to(root).parts
        if any(part in EXCLUDED_PARTS for part in rel_parts):
            continue
        yield path


def load_pyproject(path: Path) -> Optional[Dict[str, object]]:
    try:
        content = path.read_text(encoding='utf-8-sig')
        data = tomllib.loads(content)
    except (OSError, TypeError, ValueError) as exc:
        raise ValueError(f'Failed to parse {path}: {exc}') from exc
    project = data.get('project')
    if not isinstance(project, dict):
        return None
    return project


def _collect_duplicates(values: List[str]) -> Set[str]:
    seen: Set[str] = set()
    duplicates: Set[str] = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    return duplicates


def _normalize_optional_deps(
    optional_deps: Mapping[str, object],
    *,
    rel_path: str,
    errors: List[str],
) -> Dict[str, List[str]]:
    normalized: Dict[str, List[str]] = {}
    for group, deps in optional_deps.items():
        if deps is None:
            normalized[group] = []
            continue
        if not isinstance(deps, list):
            errors.append(f'{rel_path}: optional group {group!r} must be a list')
            continue
        group_deps: List[str] = []
        for dep in deps:
            if not isinstance(dep, str):
                errors.append(
                    f'{rel_path}: optional group {group!r} contains non-string dependency: {dep!r}'
                )
                continue
            group_deps.append(dep)
        duplicates = _collect_duplicates(group_deps)
        if duplicates:
            errors.append(
                f'{rel_path}: optional group {group!r} has duplicate entries: {sorted(duplicates)}'
            )
        normalized[group] = group_deps
    return normalized


def _validate_mece(
    groups: Dict[str, List[str]],
    *,
    rel_path: str,
    errors: List[str],
) -> None:
    name_to_groups: Dict[str, Set[str]] = {}
    for group, deps in groups.items():
        if group == 'all':
            continue
        for dep in deps:
            name = parse_requirement_name(dep)
            if not name:
                errors.append(f'{rel_path}: invalid dependency name in group {group!r}: {dep!r}')
                continue
            name_to_groups.setdefault(name, set()).add(group)
    overlaps = {name: groups for name, groups in name_to_groups.items() if len(groups) > 1}
    if overlaps:
        details = ', '.join(f'{name}={sorted(groups)}' for name, groups in sorted(overlaps.items()))
        errors.append(f'{rel_path}: optional dependency overlaps across groups: {details}')


def _parse_self_extra(requirement: str, project_name: str) -> Optional[str]:
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}[') or not base.endswith(']'):
        return None
    extras = base[len(project_name) + 1 : -1]
    if not extras or ',' in extras:
        return None
    return extras


def _validate_all_group(
    groups: Dict[str, List[str]],
    *,
    project_name: str,
    rel_path: str,
    errors: List[str],
) -> None:
    if 'all' not in groups:
        if groups:
            errors.append(f'{rel_path}: optional group "all" is required')
        return
    all_group = groups.get('all') or []
    extras: List[str] = []
    for requirement in all_group:
        extra = _parse_self_extra(requirement, project_name)
        if extra is None:
            errors.append(
                f'{rel_path}: optional group "all" must reference {project_name}[<extra>]: {requirement!r}'
            )
            continue
        extras.append(extra)
    duplicate_extras = _collect_duplicates(extras)
    if duplicate_extras:
        errors.append(
            f'{rel_path}: optional group "all" has duplicate extras: {sorted(duplicate_extras)}'
        )
    expected_order = [name for name in groups if name != 'all']
    expected = set(expected_order)
    actual = set(extras)
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing:
        errors.append(f'{rel_path}: optional group "all" missing extras: {missing}')
    if extra:
        errors.append(f'{rel_path}: optional group "all" has unknown extras: {extra}')
    if not missing and not extra and not duplicate_extras and extras != expected_order:
        errors.append(
            f'{rel_path}: optional group "all" must list extras in declared order: {expected_order}'
        )


def _run(args) -> int:
    root = repo_root() if args.root is None else Path(args.root).resolve()
    errors: List[str] = []

    for path in iter_pyprojects(root):
        rel_path = path.relative_to(root).as_posix()
        project = load_pyproject(path)
        if project is None:
            continue
        project_name = project.get('name')
        if not isinstance(project_name, str) or not project_name:
            errors.append(f'{rel_path}: project.name is required for optional extras validation')
            continue
        optional_deps = project.get('optional-dependencies')
        if optional_deps is None:
            continue
        if not isinstance(optional_deps, Mapping):
            errors.append(f'{rel_path}: optional-dependencies must be a mapping')
            continue

        groups = _normalize_optional_deps(optional_deps, rel_path=rel_path, errors=errors)
        _validate_mece(groups, rel_path=rel_path, errors=errors)
        _validate_all_group(
            groups,
            project_name=project_name,
            rel_path=rel_path,
            errors=errors,
        )

    if errors:
        print('Optional extras validation errors:')
        for error in errors:
            print(f'- {error}')
        return 1

    print('Optional extras validation passed.')
    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

# ============================================================================
# Module State
# ============================================================================

EXCLUDED_PARTS = {
    '.git',
    '.tox',
    '.venv',
    'venv',
    'var',
}
