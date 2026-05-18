"""Tests for package-data module payload scan policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.package.layout.payload.module_scan import _collect_module_payload_issues
from di_effect_tooling.repo.package.layout.policy import PackageDataLayoutPolicy
from tests._factories import write_text_fixture

# ============================================================================
# Test Data
# ============================================================================


def _policy(*, forbidden_dir_names: object = ()) -> PackageDataLayoutPolicy:
    return PackageDataLayoutPolicy(
        packages_root='packages',
        pkgdata_dir='pkgdata',
        disallowed_storage_dirs=('resources', 'assets', 'data', 'templates', 'fixtures'),
        forbidden_dir_names=tuple(str(item) for item in forbidden_dir_names),
        python_module_suffixes=('.py', '.pyi'),
        package_typed_marker='py.typed',
        ignored_dir_names=('__pycache__',),
        forbidden_root_files=('CHANGELOG.md',),
        forbidden_root_file_stems=(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_module_payload_issues_reports_forbidden_dir_name(tmp_path: Path) -> None:
    root = tmp_path
    module_root = root / 'packages' / 'demo' / 'src' / 'demo'
    docs_path = write_text_fixture(module_root / 'docs' / 'guide.md', '# Guide\n')
    tracked = {docs_path.relative_to(root).as_posix()}

    issues = _collect_module_payload_issues(
        module_root,
        root,
        tracked,
        policy=_policy(forbidden_dir_names=('docs',)),
    )

    assert issues == [
        'Package module directory name is forbidden: packages/demo/src/demo/docs',
        'Static package payload must live under "pkgdata": packages/demo/src/demo/docs/guide.md',
    ]


def test_collect_module_payload_issues_ignores_untracked_forbidden_dir_name(
    tmp_path: Path,
) -> None:
    root = tmp_path
    module_root = root / 'packages' / 'demo' / 'src' / 'demo'
    write_text_fixture(module_root / 'docs' / 'guide.md', '# Guide\n')

    issues = _collect_module_payload_issues(
        module_root,
        root,
        set(),
        policy=_policy(forbidden_dir_names=('docs',)),
    )

    assert issues == []


def test_collect_module_payload_issues_allows_python_package_dir_name(
    tmp_path: Path,
) -> None:
    root = tmp_path
    module_root = root / 'packages' / 'demo' / 'src' / 'demo'
    init_path = write_text_fixture(module_root / 'docs' / '__init__.py', '')
    module_path = write_text_fixture(module_root / 'docs' / 'guide.py', 'VALUE = 1\n')
    tracked = {
        init_path.relative_to(root).as_posix(),
        module_path.relative_to(root).as_posix(),
    }

    issues = _collect_module_payload_issues(
        module_root,
        root,
        tracked,
        policy=_policy(forbidden_dir_names=('docs',)),
    )

    assert issues == []
