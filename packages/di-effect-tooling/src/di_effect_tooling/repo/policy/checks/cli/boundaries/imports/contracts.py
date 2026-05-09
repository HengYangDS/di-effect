"""Import-boundary contract CLI.

Responsibility: validate typed import boundary contracts and core-internal boundary rules for
tracked non-package sources.
Usage: invoke via `di-effect repo check boundaries import-contracts`.
Boundary: reads policy/contracts only and emits one structured report; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import cast

import di_effect_tooling.repo.policy.contracts.imports.boundary.policy.settings as import_boundary_settings
import di_effect_tooling.repo.policy.contracts.imports.boundary.policy.state as import_boundary_policy
import di_effect_tooling.repo.policy.contracts.imports.boundary.scope.files as import_boundary_scope
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_no_arg_check_cli
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.repo.module.import_surface import module_name_for_path
from di_effect_tooling.repo.module.import_surface import package_name_for_module
from di_effect_tooling.repo.module.import_surface import resolve_non_package_parent_module_file
from di_effect_tooling.repo.package.policy.topology.loading import load_package_topology_policy
from di_effect_tooling.repo.policy.contracts.imports.boundary.model import (
    ImportBoundaryForbiddenModuleImportContract,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.model import (
    ImportBoundarySourceScopeContract,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.scope.fingerprint import (
    cache_key as import_boundary_cache_key,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.scope.fingerprint import (
    compute_fingerprint as compute_import_boundary_fingerprint,
)
from di_effect_tooling.repo.python_ast.inspection import iter_import_targets
from di_effect_tooling.repo.python_ast.inspection import iter_top_level_symbol_definitions
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = import_boundary_settings.CACHE_ENV
CACHE_PATH_ENV = import_boundary_settings.CACHE_PATH_ENV
CACHE_VERSION = import_boundary_settings.CACHE_VERSION
DEFAULT_CACHE_PATH = import_boundary_settings.DEFAULT_CACHE_PATH
_ENTRYPOINT_PATH = Path(__file__).resolve()

# ============================================================================
# Private Helpers
# ============================================================================


def _package_topology_by_name() -> dict:
    """Return package topology rows keyed by package name."""
    return load_package_topology_policy().by_name


def _scan_roots() -> Tuple[str, ...]:
    """Return roots scanned by the import-boundary contract."""
    return tuple(import_boundary_policy.IMPORT_BOUNDARY_SCAN_ROOTS)


def _exempt_path_prefixes() -> Tuple[str, ...]:
    """Return path prefixes exempt from internal import checks."""
    return tuple(import_boundary_policy.IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES)


def _forbidden_internal_prefixes() -> Tuple[str, ...]:
    """Return forbidden internal module prefixes."""
    return tuple(import_boundary_policy.IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES)


def _forbidden_core_primitives() -> Set[str]:
    """Return core primitive names that cannot be shadowed locally."""
    return set(
        cast(
            Tuple[str, ...],
            import_boundary_policy.IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES,
        )
    )


def _forbidden_module_import_rows() -> Tuple[ImportBoundaryForbiddenModuleImportContract, ...]:
    """Return owner-bound module import prohibition rows."""
    return tuple(import_boundary_policy.IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS)


def _ordered_source_scope_rows() -> Tuple[ImportBoundarySourceScopeContract, ...]:
    """Return source-scope rows ordered from most specific to least specific."""
    return tuple(
        sorted(
            import_boundary_policy.IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS,
            key=lambda row: len(row.path_prefix),
            reverse=True,
        )
    )


def _allowed_target_packages_by_path_prefix() -> Dict[str, Set[str]]:
    """Return allowed target packages keyed by source path prefix."""
    return {
        path_prefix: set(packages)
        for path_prefix, packages in (
            import_boundary_policy.IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX.items()
        )
    }


def _module_internal_prefix(module: str) -> Optional[str]:
    """Return the forbidden internal prefix matched by one module."""
    for prefix in _forbidden_internal_prefixes():
        if module == prefix or module.startswith(prefix + '.'):
            return prefix
    return None


def _matched_forbidden_module_import(
    module: str,
) -> Optional[ImportBoundaryForbiddenModuleImportContract]:
    """Return the exact forbidden module-import row matched by one module."""
    for row in _forbidden_module_import_rows():
        row_module = str(getattr(row, 'module', '') or '')
        if module == row_module:
            return row
    return None


def _is_allowed_forbidden_module_import_path(
    rel_path: str,
    row: ImportBoundaryForbiddenModuleImportContract,
) -> bool:
    """Return whether one path is allowed to import a forbidden owner-bound module."""
    return any(
        rel_path.startswith(str(prefix or ''))
        for prefix in tuple(getattr(row, 'allowed_path_prefixes', ()) or ())
    )


def _is_exempt_path(path: Path, root: Path) -> bool:
    """Return whether one path is exempt from internal import checks."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return any(rel.startswith(prefix) for prefix in _exempt_path_prefixes())


def _source_scope_for_relpath(rel_path: str) -> Optional[ImportBoundarySourceScopeContract]:
    """Return the source-scope row governing one repository-relative path."""
    for row in _ordered_source_scope_rows():
        if rel_path.startswith(row.path_prefix):
            return row
    return None


def _collect_boundary_violations(  # noqa: C901
    root: Path,
    boundary_files: Optional[Iterable[Path]] = None,
) -> Tuple[List[str], List[str]]:
    """Return internal-boundary and source-scope import violations."""
    internal_violations: List[str] = []
    source_scope_violations: List[str] = []
    files = (
        boundary_files
        if boundary_files is not None
        else import_boundary_scope.resolve_boundary_files(
            root,
            scan_roots=_scan_roots(),
        )
    )
    for path in files:
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8', errors='ignore')
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        exempt_path = _is_exempt_path(path, root)
        package_path = rel.startswith('packages/')
        source_scope = None if package_path else _source_scope_for_relpath(rel)
        missing_scope_reported = False
        for target in iter_import_targets(tree):
            if not exempt_path and _module_internal_prefix(target.module) is not None:
                internal_violations.append(
                    f'{rel}:{target.lineno}: forbidden core-internal module import outside exempt boundary: {target.module}'
                )
            forbidden_import = _matched_forbidden_module_import(target.module)
            if forbidden_import is not None and not _is_allowed_forbidden_module_import_path(
                rel,
                forbidden_import,
            ):
                internal_violations.append(
                    f'{rel}:{target.lineno}: forbidden owner-bound module import outside allowed boundary: {target.module}'
                )
            internal_violations.extend(
                _non_package_parent_import_violations(
                    root,
                    rel=rel,
                    module=target.module,
                    lineno=target.lineno,
                )
            )
            if package_path:
                continue
            target_package = package_name_for_module(target.module)
            if target_package is None:
                continue
            if source_scope is None:
                if not missing_scope_reported:
                    source_scope_violations.append(
                        f'{rel}:1: source scope is undefined; update import_boundary_contracts.toml [source_scope]'
                    )
                    missing_scope_reported = True
                continue
            allowed_packages = _allowed_target_packages_by_path_prefix().get(
                source_scope.path_prefix
            )
            if allowed_packages is None:
                source_scope_violations.append(
                    f'{rel}:1: allowed target contract is missing for "{source_scope.path_prefix}"; '
                    'update import_boundary_contracts.toml [source_scope]'
                )
                break
            if target_package in allowed_packages:
                continue
            source_scope_violations.append(
                f'{rel}:{target.lineno}: import boundary contract violation for "{source_scope.path_prefix}" ({source_scope.source_scope_id}): {target_package} via {target.module}'
            )
        if exempt_path:
            continue
        for symbol in iter_top_level_symbol_definitions(tree):
            if symbol.name not in _forbidden_core_primitives():
                continue
            internal_violations.append(
                f'{rel}:{symbol.lineno}: {symbol.kind} "{symbol.name}" shadows core primitive; reuse di_effect_core abstraction'
            )
    return internal_violations, source_scope_violations


def _non_package_parent_import_violations(
    root: Path,
    *,
    rel: str,
    module: str,
    lineno: int,
) -> List[str]:
    """Return violations for imports that extend repository ``.py`` modules."""
    non_package_parent = resolve_non_package_parent_module_file(root, module)
    if non_package_parent is None:
        return []
    parent_module = module_name_for_path(root, non_package_parent) or module
    return [
        f'{rel}:{lineno}: repository module imported as a package: {module} extends non-package module {parent_module}'
    ]


def _collect_internal_module_boundary_violations(root: Path) -> List[str]:
    """Return forbidden internal module import violations."""
    return _collect_boundary_violations(root)[0]


def _collect_source_scope_violations(root: Path) -> List[str]:
    """Return source-scope target package violations."""
    return _collect_boundary_violations(root)[1]


def _collect_contract_topology_violations() -> List[str]:
    """Return contract rows that reference unknown package topology."""
    violations: List[str] = []
    seen = set()
    topology_by_name = _package_topology_by_name()
    allowed_target_packages = _allowed_target_packages_by_path_prefix()
    for row in _ordered_source_scope_rows():
        allowed_packages = allowed_target_packages.get(row.path_prefix)
        if allowed_packages is None:
            continue
        for target_package in sorted(allowed_packages):
            if target_package in topology_by_name:
                continue
            key = (row.path_prefix, target_package)
            if key in seen:
                continue
            seen.add(key)
            violations.append(
                f'import_boundary_contracts.toml: source scope "{row.path_prefix}" ({row.source_scope_id}) references unknown or '
                f'retired package {target_package!r}'
            )
    return violations


def _failure_report_sections(
    *,
    policy_violations: List[str],
    internal_violations: List[str],
    source_scope_violations: List[str],
) -> List[dict]:
    """Return structured report sections for import-boundary failures."""
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Policy violations', len(policy_violations)),
                ('Core internal violations', len(internal_violations)),
                ('Source-scope violations', len(source_scope_violations)),
                (
                    'Issues',
                    len(policy_violations)
                    + len(internal_violations)
                    + len(source_scope_violations),
                ),
            ],
        )
    ]
    if policy_violations:
        sections.append(section_payload('Policy Violations', bullets=policy_violations))
    if internal_violations:
        sections.append(
            section_payload('Core Internal Boundary Violations', bullets=internal_violations)
        )
    if source_scope_violations:
        sections.append(
            section_payload('Source-Scope Contract Violations', bullets=source_scope_violations)
        )
    sections.append(
        section_payload(
            'Hint',
            bullets=[
                'remove unknown or retired package targets from import_boundary_contracts.toml',
                'remove forbidden core-internal imports or primitive shadowing outside exempt boundaries',
                'route owner-bound modules through their public registry projection outside owner paths',
                'update import_boundary_contracts.toml [source_scope] when allowed package dependencies change',
            ],
        )
    )
    return sections


def _render_failure_report(
    policy_violations: List[str],
    internal_violations: List[str],
    source_scope_violations: List[str],
) -> str:
    """Render a human-facing import-boundary failure report."""
    return render_report_payload(
        'Import boundary contracts',
        _failure_report_sections(
            policy_violations=policy_violations,
            internal_violations=internal_violations,
            source_scope_violations=source_scope_violations,
        ),
    )


def _run_contract_check(root: Path, boundary_files: Sequence[Path]) -> int:
    """Run import-boundary validation for resolved boundary files."""
    policy_violations = _collect_contract_topology_violations()
    internal_boundary_violations, source_scope_violations = _collect_boundary_violations(
        root,
        boundary_files,
    )

    failed = bool(policy_violations or internal_boundary_violations or source_scope_violations)
    return emit_structured_check_outcome(
        'Import boundary contracts',
        failed=failed,
        sections=(
            _failure_report_sections(
                policy_violations=policy_violations,
                internal_violations=internal_boundary_violations,
                source_scope_violations=source_scope_violations,
            )
            if failed
            else ()
        ),
        report_type='import_boundary_contracts',
    )


def _run() -> int:
    root = repo_root()
    boundary_files = import_boundary_scope.resolve_boundary_files(
        root,
        scan_roots=_scan_roots(),
    )
    cache_key = import_boundary_cache_key(boundary_files)
    return run_fingerprint_check(
        title='Import boundary contracts',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=cache_key,
        fingerprint_provider=lambda: compute_import_boundary_fingerprint(
            root,
            boundary_files,
            script_path=_ENTRYPOINT_PATH,
        ),
        run_check=lambda _cache_state: _run_contract_check(root, boundary_files),
    )


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('repo.check.boundaries.import-contracts'),
) -> int:
    """CLI entrypoint."""
    return run_no_arg_check_cli(
        'Import boundary contracts',
        argv,
        usage=command_name,
        description='Validate typed import boundary contracts and core internal boundary rules.',
        run_check=_run,
    )
