"""Optional-extras CLI.

Responsibility: validate optional-dependency group structure and `all` extra alignment.
Usage: invoke via `di-effect repo check dependencies optional-extras`.
Boundary: pyproject scanning and report emission only; optional-dependency policy stays package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.packaging.project_dependencies import extract_project_optional_dependencies
from di_effect_tooling.packaging.pyproject_io import load_project_table
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

EXCLUDED_PARTS: set[str] = set(DEFAULT_SKIP_PARTS)
CHECK_TITLE = 'Optional extras'
CHECK_USAGE = (
    build_command_plane_tool_text('repo.check.dependencies.optional-extras') + ' [--root PATH]'
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.dependencies.optional-extras')
CHECK_HINT = (
    'keep optional-dependencies groups mutually exclusive and keep the all extra '
    'aligned with declared extras'
)
CHECK_DESCRIPTION = 'Validate optional dependency groups for SSOT/MECE.'
_EXPLICIT_OPTIONS = {
    'root': ('--root',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help=CHECK_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    root: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--root',
            help='Repository root override.',
            show_default=False,
        ),
    ] = None,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Validate optional dependency groups for SSOT/MECE."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_optional_extras_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_pyprojects(root: Path) -> Iterable[Path]:
    return iter_paths_by_glob(root, ['pyproject.toml'], skip_parts=EXCLUDED_PARTS)


def _collect_duplicates(values: list[str]) -> set[str]:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    return duplicates


def _normalize_optional_deps(
    project: Mapping[str, object],
    *,
    rel_path: str,
    errors: list[str],
) -> dict[str, list[str]] | None:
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
    groups: dict[str, list[str]],
    *,
    rel_path: str,
    errors: list[str],
) -> None:
    name_to_groups: dict[str, set[str]] = {}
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


def _parse_self_extra(requirement: str, project_name: str) -> str | None:
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}[') or not base.endswith(']'):
        return None
    extras = base[len(project_name) + 1 : -1]
    if not extras or ',' in extras:
        return None
    return extras


def _validate_all_group(
    groups: dict[str, list[str]],
    *,
    project_name: str,
    rel_path: str,
    errors: list[str],
) -> None:
    if 'all' not in groups:
        if groups:
            errors.append(f'{rel_path}: optional group "all" is required')
        return
    all_group = groups['all']
    extras: list[str] = []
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
    errors: list[str] = []
    checked_projects = 0

    for path in _iter_pyprojects(root):
        rel_path = path.relative_to(root).as_posix()
        try:
            project = load_project_table(path, required=False)
        except ValueError as exc:
            emit_check_error(CHECK_TITLE, reason=_format_pyproject_error(rel_path, exc))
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
        CHECK_TITLE,
        rows=[('Projects', checked_projects)],
        issues=errors,
        hint=CHECK_HINT,
        issue_title='Validation errors',
        success_detail='all optional-dependencies groups satisfy SSOT/MECE rules',
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
