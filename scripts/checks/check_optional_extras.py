"""Validate optional dependency groups for SSOT/MECE."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.packaging.pyproject_io import load_project_table
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

EXCLUDED_PARTS = DEFAULT_SKIP_PARTS

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate optional-dependencies groups for SSOT/MECE.', add_completion=False)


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
    """Run the command."""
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


# ============================================================================
# Helpers
# ============================================================================


def _iter_pyprojects(root: Path) -> Iterable[Path]:
    """Iterate pyprojects."""
    return iter_paths_by_glob(root, ['pyproject.toml'], skip_parts=EXCLUDED_PARTS)


def _collect_duplicates(values: List[str]) -> Set[str]:
    """Return collect duplicates."""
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
    """Normalize optional deps."""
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
    """Validate mece."""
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
    """Parse self extra."""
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
    """Validate all group."""
    if 'all' not in groups:
        if groups:
            errors.append(f'{rel_path}: optional group "all" is required')
        return
    all_group = groups['all']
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


def _format_pyproject_error(rel_path: str, exc: ValueError) -> str:
    """Return one stable repo-relative pyproject error message."""
    message = str(exc).strip()
    prefix = 'pyproject.toml: '
    if message.startswith(prefix):
        message = message[len(prefix) :]
    return '{0}: {1}'.format(rel_path, message)


def _run(args) -> int:
    """Run."""
    root = repo_root() if args.root is None else Path(args.root).resolve()
    errors: List[str] = []
    checked_projects = 0

    for path in _iter_pyprojects(root):
        rel_path = path.relative_to(root).as_posix()
        try:
            project = load_project_table(path, required=False)
        except ValueError as exc:
            emit_check_error('Optional extras', reason=_format_pyproject_error(rel_path, exc))
            return 2
        if project is None:
            continue
        checked_projects += 1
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
        emit_check_failure_report(
            'Optional extras',
            rows=[('Projects', checked_projects)],
            issues=errors,
            hint=(
                'keep optional-dependencies groups mutually exclusive and keep the all extra '
                'aligned with declared extras'
            ),
            issue_title='Validation errors',
        )
        return 1

    emit_check_success(
        'Optional extras',
        detail='all optional-dependencies groups satisfy SSOT/MECE rules',
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
