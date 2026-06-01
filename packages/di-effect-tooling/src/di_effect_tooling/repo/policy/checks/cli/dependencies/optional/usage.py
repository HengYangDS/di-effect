"""Optional-dependency-usage CLI.

Responsibility: validate optional import guards against declared package extras.
Usage: invoke via `di-effect repo check dependencies optional-usage`.
Boundary: package source scanning and report emission only; optional-dependency policy stays package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Annotated

import di_effect_core.optional.catalog as optional_catalog
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.package.inventory.dependencies import (
    extract_package_optional_dependencies,
)
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    OPTIONAL_DEPENDENCIES_IGNORE_UNUSED,
)
from di_effect_tooling.repo.policy.checks.quality.optional_dependencies import (
    OPTIONAL_DEPENDENCIES_SOURCE_HINTS,
)
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Optional dependency usage'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.dependencies.optional-usage')
OPTIONAL_SOURCE_HINTS = OPTIONAL_DEPENDENCIES_SOURCE_HINTS
IGNORE_UNUSED = {
    package_name: set(entries)
    for package_name, entries in OPTIONAL_DEPENDENCIES_IGNORE_UNUSED.items()
}
_EXPLICIT_OPTIONS = {
    'verbose': ('--verbose',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check optional() usage matches optional-dependencies.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    verbose: Annotated[
        bool,
        cyclopts.Parameter(
            name='--verbose',
            negative=False,
            help='Emit blank lines between packages.',
            show_default=False,
        ),
    ] = False,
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
    """Validate optional() usage against package optional-dependencies."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_optional_dependency_usage_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _extract_optional_dependencies(package: PackageRecord) -> set[str]:
    names: set[str] = set()
    for dependencies in extract_package_optional_dependencies(package).values():
        for dependency in dependencies:
            if _is_self_extra(dependency, package.name):
                continue
            name = parse_requirement_name(dependency)
            if name:
                names.add(name)
    return names


def _scan_optional_usage(src_dir: Path) -> set[str]:
    names: set[str] = set()
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        names.update(_scan_optional_usage_text(text, filename=path.as_posix()))
    names.update(_scan_registry_backed_optional_usage(src_dir))
    return names


def _scan_optional_usage_text(text: str, *, filename: str) -> set[str]:
    if not _may_need_optional_usage_scan(text):
        return set()
    try:
        tree = ast.parse(text, filename=filename)
    except SyntaxError:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        dependency_name = _optional_dependency_name(node)
        if dependency_name:
            names.add(dependency_name.lower())
    return names


def _scan_registry_backed_optional_usage(src_dir: Path) -> set[str]:
    if not (
        _has_registry_backed_optional_helper(src_dir)
        or _has_optional_dependency_probe_helper(src_dir)
        or _has_static_optional_dependency_registry(src_dir)
    ):
        return set()
    return _scan_provider_package_distributions(src_dir)


def _has_static_optional_dependency_registry(src_dir: Path) -> bool:
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        if _may_contain_static_package_distribution(text):
            return True
    return False


def _has_registry_backed_optional_helper(src_dir: Path) -> bool:
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        if 'optional(' not in text or '.distribution' not in text:
            continue
        if _has_registry_backed_optional_call(text, filename=path.as_posix()):
            return True
    return False


def _has_registry_backed_optional_call(text: str, *, filename: str) -> bool:
    try:
        tree = ast.parse(text, filename=filename)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _call_name(node.func) != 'optional' or not node.args:
            continue
        if _attribute_name(node.args[0]) == 'distribution':
            return True
    return False


def _has_optional_dependency_probe_helper(src_dir: Path) -> bool:
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        if _has_optional_dependency_probe_helper_text(text):
            return True
    return False


def _has_optional_dependency_probe_helper_text(text: str) -> bool:
    return (
        'build_optional_dependency_probe(' in text
        or 'build_optional_dependency_probe_record(' in text
        or 'build_optional_dependency_probe_mapping(' in text
    ) and '.package' in text


def _scan_provider_package_distributions(src_dir: Path) -> set[str]:
    names: set[str] = set()
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        if not _may_contain_static_package_distribution(text):
            continue
        names.update(_scan_provider_package_distributions_text(text, filename=path.as_posix()))
        names.update(_scan_ecosystem_package_distributions_text(text, filename=path.as_posix()))
    return names


def _may_contain_static_package_distribution(text: str) -> bool:
    return (
        'distribution=' in text
        or 'ecosystem_optional_dependency_descriptor(' in text
        or 'ecosystem_package_record(' in text
        or '_provider_package(' in text
    )


def _scan_provider_package_distributions_text(text: str, *, filename: str) -> set[str]:
    try:
        tree = ast.parse(text, filename=filename)
    except SyntaxError:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or _call_name(node.func) not in (
            'ProviderPackage',
            'OptionalDependencyDescriptor',
        ):
            continue
        for keyword in node.keywords:
            if keyword.arg != 'distribution':
                continue
            dependency_name = string_literal_value(keyword.value)
            if dependency_name:
                names.add(dependency_name.lower())
    return names


def _scan_ecosystem_package_distributions_text(text: str, *, filename: str) -> set[str]:
    try:
        tree = ast.parse(text, filename=filename)
    except SyntaxError:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        if _call_name(node.func) not in (
            'ecosystem_optional_dependency_descriptor',
            'ecosystem_package_record',
            '_provider_package',
        ):
            continue
        package_id = _catalog_package_id(node.args[0])
        if package_id is None:
            continue
        try:
            names.add(optional_catalog.ecosystem_package_record(package_id).distribution.lower())
        except KeyError:
            continue
    return names


def _catalog_package_id(node: ast.AST) -> str | None:
    literal = string_literal_value(node)
    if literal is not None:
        return literal
    if isinstance(node, ast.Name):
        value = getattr(optional_catalog, node.id, None)
        return value if isinstance(value, str) else None
    return None


def _may_need_optional_usage_scan(text: str) -> bool:
    return any(hint in text for hint in OPTIONAL_SOURCE_HINTS)


def _optional_dependency_name(node: ast.AST) -> str | None:
    if not isinstance(node, ast.Call):
        return None
    if _call_name(node.func) not in ('optional', 'require_optional'):
        return None
    if not node.args:
        return None
    return string_literal_value(node.args[0])


def _call_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _attribute_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _is_self_extra(requirement: str, project_name: str) -> bool:
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _render_mismatch_issue(
    package_name: str,
    missing: set[str],
    unused: set[str],
    *,
    verbose: bool,
) -> str:
    details: list[str] = []
    if missing:
        details.append(f'missing in optional-dependencies: {", ".join(sorted(missing))}')
    if unused:
        details.append(f'unused optional-dependencies: {", ".join(sorted(unused))}')
    if verbose:
        return '\n'.join([package_name, *details])
    return f'{package_name}: {"; ".join(details)}'


def _run_optional_dependency_usage_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    mismatches: list[tuple[str, set[str], set[str]]] = []
    package_records = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if package_records is None:
        return PACKAGE_METADATA_ERROR_EXIT_CODE

    for package in package_records:
        src_dir = package.directory / 'src'
        if not src_dir.exists():
            continue
        try:
            optional_deps = _extract_optional_dependencies(package)
        except TypeError as exc:
            emit_check_error(CHECK_TITLE, reason=str(exc))
            return PACKAGE_METADATA_ERROR_EXIT_CODE
        optional_usage = _scan_optional_usage(src_dir)
        missing = optional_usage - optional_deps
        ignore_unused = IGNORE_UNUSED.get(package.directory_name, set())
        unused = {name for name in optional_deps - optional_usage if name not in ignore_unused}
        if missing or unused:
            mismatches.append((package.directory_name, missing, unused))

    mismatches.sort(key=lambda item: item[0])
    return emit_issue_check_outcome(
        CHECK_TITLE,
        rows=[('Packages', len(mismatches))],
        issues=[
            _render_mismatch_issue(
                package_name,
                missing,
                unused,
                verbose=bool(cli_args.verbose),
            )
            for package_name, missing, unused in mismatches
        ],
        hint=(
            'align optional() usage with project.optional-dependencies and remove stale '
            'dependency declarations or update the ignore policy'
        ),
        issue_title='Package mismatches',
        success_detail='all optional() usages match package optional-dependencies',
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
