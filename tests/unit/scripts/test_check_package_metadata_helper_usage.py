"""Tests for scripts.checks.check_package_metadata_helper_usage."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_package_metadata_helper_usage as module

# ============================================================================
# Helpers
# ============================================================================


def _write_script(root: Path, rel_path: str, content: str) -> None:
    """Write one script file under the temporary repo root."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_inline_root_pyproject_load(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'import di_effect_tooling.packaging.pyproject_io as pyproject_io',
                '',
                'def run(root):',
                '    return pyproject_io.load_pyproject(root / "pyproject.toml")',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['scripts/sample.py:4: direct pyproject load via load_pyproject']


def test_collect_issues_flags_direct_load_pyproject_import_alias(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'from di_effect_tooling.packaging.pyproject_io import load_pyproject as load_package',
                '',
                'def run(root):',
                '    return root',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:1: direct helper import from di_effect_tooling.packaging.pyproject_io: load_pyproject'
    ]


def test_collect_issues_flags_tolerant_package_catalog_usage(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'import di_effect_tooling.repo.package_catalog as package_catalog',
                '',
                'def run(root):',
                '    return package_catalog.collect_package_records(root)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:4: tolerant package catalog access via collect_package_records'
    ]


def test_collect_issues_flags_direct_tolerant_package_catalog_import(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.package_catalog import collect_package_records as collect_records',
                '',
                'def run(root):',
                '    return root',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:1: direct helper import from di_effect_tooling.repo.package_catalog: collect_package_records'
    ]


def test_collect_issues_flags_direct_strict_package_catalog_usage(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'import di_effect_tooling.repo.package_catalog as package_catalog',
                '',
                'def run(root):',
                '    return package_catalog.collect_package_records_strict(root)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:4: direct strict package catalog access via collect_package_records_strict'
    ]


def test_collect_issues_flags_direct_strict_package_catalog_import_alias(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.package_catalog import collect_package_records_strict as collect_records',
                '',
                'def run(root):',
                '    return root',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:1: direct helper import from di_effect_tooling.repo.package_catalog: collect_package_records_strict'
    ]


def test_collect_issues_flags_direct_package_record_resolution(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'import di_effect_tooling.repo.package_catalog as package_catalog',
                '',
                'def run(packages, selections):',
                '    return package_catalog.resolve_package_records(packages, selections)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:4: direct package record resolution via resolve_package_records'
    ]


def test_collect_issues_flags_direct_package_record_resolution_import_alias(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.package_catalog import resolve_package_records as resolve_records',
                '',
                'def run(packages, selections):',
                '    return packages, selections',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:1: direct helper import from di_effect_tooling.repo.package_catalog: resolve_package_records'
    ]


def test_collect_issues_flags_wildcard_package_catalog_import(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.package_catalog import *',
                '',
                'def run(root):',
                '    return root',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:1: wildcard import from di_effect_tooling.repo.package_catalog hides disallowed package metadata helpers'
    ]


def test_collect_issues_deduplicates_direct_import_and_call(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.package_catalog import collect_package_records',
                '',
                'def run(root):',
                '    return collect_package_records(root)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sample.py:1: direct helper import from di_effect_tooling.repo.package_catalog: collect_package_records'
    ]


def test_collect_issues_allows_package_metadata_runtime_usage(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'from di_effect_tooling.cli.package_metadata_runtime import collect_package_records_or_raise',
                '',
                'def run(root):',
                '    return collect_package_records_or_raise(root=root)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_package_catalog_type_and_extract_imports(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.package_catalog import PackageRecord',
                'from di_effect_tooling.repo.package_catalog import extract_package_dependencies',
                '',
                'def run(package: PackageRecord):',
                '    return extract_package_dependencies(package)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_scripts_without_package_metadata_access(tmp_path: Path) -> None:
    _write_script(
        tmp_path,
        'scripts/sample.py',
        '\n'.join(
            [
                'def run(path):',
                '    return path',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []
