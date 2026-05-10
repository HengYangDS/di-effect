"""Tests for OpenSpec boundary import discipline."""

# ============================================================================
# Imports
# ============================================================================

import ast

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

REPO_ROOT = repository_root()
SOURCE_ROOT = REPO_ROOT / 'packages' / 'di-effect-tooling' / 'src'
BOUNDARY_CASES = (
    {
        'name': 'openspec validation',
        'absolute_roots': ('di_effect_tooling.repo.openspec_spec.validation.checks',),
        'root_aliases': ('checks',),
        'scan_paths': (
            REPO_ROOT
            / 'packages'
            / 'di-effect-tooling'
            / 'src'
            / 'di_effect_tooling'
            / 'repo'
            / 'openspec_spec'
            / 'validation',
            REPO_ROOT
            / 'packages'
            / 'di-effect-tooling'
            / 'src'
            / 'di_effect_tooling'
            / 'repo'
            / 'openspec_spec'
            / 'delta'
            / 'path_audit.py',
            REPO_ROOT
            / 'packages'
            / 'di-effect-tooling'
            / 'src'
            / 'di_effect_tooling'
            / 'repo'
            / 'openspec_spec'
            / 'sources'
            / 'taxonomy'
            / 'reading.py',
            REPO_ROOT
            / 'tests'
            / 'unit'
            / 'di_effect_tooling'
            / 'repo'
            / 'openspec_spec'
            / 'validation',
        ),
    },
    {
        'name': 'openspec routing rendering',
        'absolute_roots': ('di_effect_tooling.repo.openspec_change.routing.rendering',),
        'root_aliases': ('rendering',),
        'scan_paths': (
            REPO_ROOT
            / 'packages'
            / 'di-effect-tooling'
            / 'src'
            / 'di_effect_tooling'
            / 'repo'
            / 'openspec_change'
            / 'routing',
            REPO_ROOT
            / 'tests'
            / 'unit'
            / 'di_effect_tooling'
            / 'repo'
            / 'openspec_change'
            / 'routing',
        ),
    },
    {
        'name': 'openspec routing snapshot build',
        'absolute_roots': ('di_effect_tooling.repo.openspec_change.routing.snapshot.build',),
        'root_aliases': ('build',),
        'scan_paths': (
            REPO_ROOT
            / 'packages'
            / 'di-effect-tooling'
            / 'src'
            / 'di_effect_tooling'
            / 'repo'
            / 'openspec_change'
            / 'routing'
            / 'snapshot',
            REPO_ROOT
            / 'tests'
            / 'unit'
            / 'di_effect_tooling'
            / 'repo'
            / 'openspec_change'
            / 'routing'
            / 'snapshot',
        ),
    },
)

# ============================================================================
# Private Helpers
# ============================================================================


def _is_package_boundary_root(module_name: str) -> bool:
    """Return whether one boundary root still resolves to a package directory."""
    module_path = SOURCE_ROOT.joinpath(*module_name.split('.'))
    return module_path.is_dir() and (module_path / '__init__.py').is_file()


def _iter_scan_files(scan_paths: object) -> None:
    """Yield Python files covered by one boundary discipline case."""
    for path in scan_paths:
        if path.is_file():
            yield path
            continue
        yield from path.rglob('*.py')


def _collect_boundary_root_import_issues(boundary_case: object) -> object:
    """Return root-package import violations for one OpenSpec boundary case."""
    issues = []
    absolute_roots = tuple(boundary_case['absolute_roots'])
    root_aliases = tuple(boundary_case['root_aliases'])
    package_roots = tuple(root for root in absolute_roots if _is_package_boundary_root(root))
    package_root_aliases = {root.rsplit('.', 1)[-1] for root in package_roots}
    for path in _iter_scan_files(boundary_case['scan_paths']):
        rel_path = path.relative_to(REPO_ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding='utf-8'), filename=rel_path)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.module in package_roots:
                    issues.append(
                        f'{rel_path}:{node.lineno}: import concrete submodule instead of `{node.module}`'
                    )
                    continue
                imported_modules = []
                if node.module is not None:
                    imported_modules.extend(f'{node.module}.{alias.name}' for alias in node.names)
                package_imports = tuple(
                    imported_module
                    for imported_module in imported_modules
                    if imported_module in package_roots
                )
                if package_imports:
                    issues.append(
                        '{}:{}: import concrete submodule instead of `{}`'.format(
                            rel_path,
                            node.lineno,
                            ', '.join(package_imports),
                        )
                    )
                    continue
                if node.level > 0 and node.module in package_root_aliases:
                    issues.append(
                        f'{rel_path}:{node.lineno}: import concrete submodule instead of `{node.module}`'
                    )
                    continue
                if node.level <= 0:
                    continue
                for alias in node.names:
                    if alias.name not in package_root_aliases:
                        continue
                    issues.append(
                        f'{rel_path}:{node.lineno}: import concrete submodule instead of `{alias.name}`'
                    )
                continue
            if not isinstance(node, ast.Import):
                continue
            for alias in node.names:
                if alias.name not in package_roots:
                    continue
                issues.append(
                    f'{rel_path}:{node.lineno}: import concrete submodule instead of `{alias.name}`'
                )
    return issues


# ============================================================================
# Tests
# ============================================================================


def test_openspec_boundary_packages_are_not_imported_from_root() -> None:
    issues = []
    for boundary_case in BOUNDARY_CASES:
        issues.extend(_collect_boundary_root_import_issues(boundary_case))
    assert issues == []
