"""Tests for di_effect_tooling.repo.package_catalog."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.package_catalog import PackageRecord
from di_effect_tooling.repo.package_catalog import collect_internal_package_names
from di_effect_tooling.repo.package_catalog import collect_package_records
from di_effect_tooling.repo.package_catalog import collect_package_records_strict
from di_effect_tooling.repo.package_catalog import extract_package_dependencies
from di_effect_tooling.repo.package_catalog import extract_package_optional_dependencies
from di_effect_tooling.repo.package_catalog import resolve_package_records

# ============================================================================
# Helpers
# ============================================================================


def _write_package(root: Path, directory_name: str, package_name: str) -> Path:
    """Write one minimal tracked package."""
    package_dir = root / 'packages' / directory_name
    package_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        package_dir / 'pyproject.toml',
        {'project': {'name': package_name, 'version': '0.3.0'}},
    )
    return package_dir


# ============================================================================
# Tests
# ============================================================================


def test_collect_package_records_loads_package_metadata(tmp_path: Path) -> None:
    package_dir = _write_package(tmp_path, 'di-effect-core', 'di-effect-core')

    records = collect_package_records(tmp_path)

    assert len(records) == 1
    assert records[0].name == 'di-effect-core'
    assert records[0].directory == package_dir
    assert records[0].pyproject_path == package_dir / 'pyproject.toml'
    assert records[0].module_name == 'di_effect_core'
    assert records[0].directory_name == 'di-effect-core'
    assert records[0].src_path == package_dir / 'src'
    assert records[0].module_path == package_dir / 'src' / 'di_effect_core'


def test_resolve_package_records_accepts_name_and_directory_aliases(tmp_path: Path) -> None:
    _write_package(tmp_path, 'di-effect-core', 'di-effect-core')
    _write_package(tmp_path, 'compat-local', 'di-effect-compat')
    records = collect_package_records(tmp_path)

    resolved = resolve_package_records(records, ['di-effect-core', 'di-effect-compat'])
    resolved_by_directory = resolve_package_records(records, ['di-effect-core', 'compat-local'])

    assert [record.name for record in resolved] == ['di-effect-compat', 'di-effect-core']
    assert [record.directory_name for record in resolved_by_directory] == [
        'compat-local',
        'di-effect-core',
    ]


def test_resolve_package_records_raises_for_unknown_selection(tmp_path: Path) -> None:
    _write_package(tmp_path, 'di-effect-core', 'di-effect-core')
    records = collect_package_records(tmp_path)

    with pytest.raises(ValueError, match=r'Unknown package\(s\): missing-package'):
        resolve_package_records(records, ['missing-package'])


def test_collect_internal_package_names_returns_lowercase_names() -> None:
    records = [
        PackageRecord(
            name='di-effect-core',
            directory=Path('packages/di-effect-core'),
            pyproject_path=Path('packages/di-effect-core/pyproject.toml'),
            project={'name': 'di-effect-core'},
            data={},
        ),
        PackageRecord(
            name='Di-Effect-Compat',
            directory=Path('packages/compat-local'),
            pyproject_path=Path('packages/compat-local/pyproject.toml'),
            project={'name': 'Di-Effect-Compat'},
            data={},
        ),
    ]

    assert collect_internal_package_names(records) == {'di-effect-core', 'di-effect-compat'}


def test_extract_package_dependencies_returns_validated_dependencies() -> None:
    package = PackageRecord(
        name='di-effect-core',
        directory=Path('packages/di-effect-core'),
        pyproject_path=Path('packages/di-effect-core/pyproject.toml'),
        project={
            'name': 'di-effect-core',
            'dependencies': ['requests>=2', 'urllib3>=2'],
        },
        data={},
    )

    assert extract_package_dependencies(package) == ['requests>=2', 'urllib3>=2']


def test_extract_package_dependencies_raises_for_invalid_shape() -> None:
    package = PackageRecord(
        name='di-effect-core',
        directory=Path('packages/di-effect-core'),
        pyproject_path=Path('packages/di-effect-core/pyproject.toml'),
        project={
            'name': 'di-effect-core',
            'dependencies': 'requests>=2',
        },
        data={},
    )

    with pytest.raises(TypeError, match=r'Invalid dependencies in'):
        extract_package_dependencies(package)


def test_extract_package_optional_dependencies_returns_validated_groups() -> None:
    package = PackageRecord(
        name='di-effect-core',
        directory=Path('packages/di-effect-core'),
        pyproject_path=Path('packages/di-effect-core/pyproject.toml'),
        project={
            'name': 'di-effect-core',
            'optional-dependencies': {
                'all': ['di-effect-core[pydantic]'],
                'pydantic': ['pydantic>=2'],
                'redis': ['redis>=5'],
            },
        },
        data={},
    )

    assert extract_package_optional_dependencies(package) == {
        'all': ['di-effect-core[pydantic]'],
        'pydantic': ['pydantic>=2'],
        'redis': ['redis>=5'],
    }


def test_extract_package_optional_dependencies_raises_for_invalid_shape() -> None:
    package = PackageRecord(
        name='di-effect-core',
        directory=Path('packages/di-effect-core'),
        pyproject_path=Path('packages/di-effect-core/pyproject.toml'),
        project={
            'name': 'di-effect-core',
            'optional-dependencies': {
                'pydantic': 'pydantic>=2',
            },
        },
        data={},
    )

    with pytest.raises(TypeError, match=r'Invalid optional dependency list in'):
        extract_package_optional_dependencies(package)


def test_collect_package_records_supports_custom_data_loader(tmp_path: Path) -> None:
    package_dir = _write_package(tmp_path, 'di-effect-core', 'di-effect-core')
    seen = []

    def _loader(path: Path):
        seen.append(path)
        return load_pyproject(path)

    records = collect_package_records(tmp_path, data_loader=_loader)

    assert [record.name for record in records] == ['di-effect-core']
    assert seen == [package_dir / 'pyproject.toml']


def test_collect_package_records_strict_formats_repo_relative_errors(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-core'
    package_dir.mkdir(parents=True, exist_ok=True)
    # Intentionally invalid TOML: allow_direct_toml_write.
    (package_dir / 'pyproject.toml').write_text(
        '[project\nname = "di-effect-core"\n',
        encoding='utf-8',
    )

    with pytest.raises(ValueError, match=r'packages/di-effect-core/pyproject\.toml:'):
        collect_package_records_strict(tmp_path)


def test_collect_package_records_strict_rejects_missing_project_table(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-core'
    package_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(package_dir / 'pyproject.toml', {'tool': {'demo': {'value': 'x'}}})

    with pytest.raises(
        ValueError,
        match=r'packages/di-effect-core/pyproject\.toml: missing \[project\] table',
    ):
        collect_package_records_strict(tmp_path)


def test_collect_package_records_strict_rejects_invalid_project_table(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-core'
    package_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(package_dir / 'pyproject.toml', {'project': 'demo'})

    with pytest.raises(
        TypeError,
        match=r'packages/di-effect-core/pyproject\.toml: invalid \[project\] table',
    ):
        collect_package_records_strict(tmp_path)


def test_collect_package_records_strict_rejects_missing_project_name(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-core'
    package_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(package_dir / 'pyproject.toml', {'project': {'version': '0.3.0'}})

    with pytest.raises(
        ValueError,
        match=r'packages/di-effect-core/pyproject\.toml: missing project\.name',
    ):
        collect_package_records_strict(tmp_path)


def test_collect_package_records_strict_rejects_invalid_project_name_type(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'di-effect-core'
    package_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(package_dir / 'pyproject.toml', {'project': {'name': 1}})

    with pytest.raises(
        TypeError,
        match=r'packages/di-effect-core/pyproject\.toml: invalid project\.name',
    ):
        collect_package_records_strict(tmp_path)
