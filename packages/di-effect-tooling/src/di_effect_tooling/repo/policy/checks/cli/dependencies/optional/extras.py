"""Optional-extras CLI.

Responsibility: validate optional-dependency group structure and `all` extra alignment.
Usage: invoke via `di-effect repo check dependencies optional-extras`.
Boundary: pyproject scanning and report emission only; optional-dependency policy stays package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.packaging.project_dependencies import extract_project_optional_dependencies
from di_effect_tooling.packaging.pyproject_io import load_project_table
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

EXCLUDED_PARTS: Set[str] = set(DEFAULT_SKIP_PARTS)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate optional-dependencies groups for SSOT/MECE.',
    add_completion=False,
)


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
    """Validate optional dependency groups for SSOT/MECE."""
    return run_local_prepared_command(
        locals(),
        runner=_run_optional_extras_check,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_pyprojects(root: Path) -> Iterable[Path]:
    return iter_paths_by_glob(root, ['pyproject.toml'], skip_parts=EXCLUDED_PARTS)


def _collect_duplicates(values: List[str]) -> Set[str]:
    seen: Set[str] = set()
    duplicates: Set[str] = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    return duplicates


def _normalize_optional_deps(
    project: Mapping[str, object],
    *,
    rel_path: str,
    errors: List[str],
) -> Optional[Dict[str, List[str]]]:
    try:
        normalized = extract_project_optional_dependencies(
            project,
            source_label=rel_path,
        )
    except TypeError as exc:
        errors.append(str(exc))
        return None

    for group, group_deps in normalized.items():
        duplicates = _collect_duplicates(group_deps)
        if duplicates:
            errors.append(
                f'{rel_path}: optional group {group!r} has duplicate entries: {sorted(duplicates)}'
            )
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
    message = str(exc).strip()
    prefix = 'pyproject.toml: '
    if message.startswith(prefix):
        message = message[len(prefix) :]
    return f'{rel_path}: {message}'


def _run_optional_extras_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root() if cli_args.root is None else Path(cli_args.root).resolve()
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
        if 'optional-dependencies' not in project or project.get('optional-dependencies') is None:
            continue

        groups = _normalize_optional_deps(project, rel_path=rel_path, errors=errors)
        if groups is None:
            continue

        _validate_mece(groups, rel_path=rel_path, errors=errors)
        _validate_all_group(
            groups,
            project_name=project_name,
            rel_path=rel_path,
            errors=errors,
        )

    return emit_issue_check_outcome(
        'Optional extras',
        rows=[('Projects', checked_projects)],
        issues=errors,
        hint=(
            'keep optional-dependencies groups mutually exclusive and keep the all extra '
            'aligned with declared extras'
        ),
        issue_title='Validation errors',
        success_detail='all optional-dependencies groups satisfy SSOT/MECE rules',
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
