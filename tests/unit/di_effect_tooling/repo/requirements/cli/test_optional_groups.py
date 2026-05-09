"""Tests for di_effect_tooling.repo.requirements.cli.optional_groups."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

import pytest

import di_effect_tooling.repo.requirements.cli.optional_groups as module
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _package_record(
    root: Path,
    directory_name: str,
    name: str,
    optional_dependencies: Dict[str, List[str]],
) -> PackageRecord:
    """Return one tracked package record with optional dependencies."""
    pyproject_path = root / 'packages' / directory_name / 'pyproject.toml'
    pyproject_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(pyproject_path, f'[project]\nname = "{name}"\n')
    project = {
        'name': name,
        'optional-dependencies': optional_dependencies,
    }
    return PackageRecord(
        name=name,
        directory=pyproject_path.parent,
        pyproject_path=pyproject_path,
        project=project,
        data={'project': project},
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_requirements_uses_package_catalog_records(tmp_path: Path) -> None:
    package_records = [
        _package_record(
            tmp_path,
            'di-effect-core',
            'di-effect-core',
            {
                'all': ['di-effect-core[pydantic]'],
                'pydantic': ['pydantic>=2'],
                'redis': ['redis>=5', 'di-effect-compat>=0.3'],
                'logging': ['structlog>=24'],
            },
        ),
        _package_record(
            tmp_path,
            'compat-local',
            'di-effect-compat',
            {
                'redis': ['redis>=5'],
                'postgres': ['psycopg>=3'],
            },
        ),
    ]
    internal = {'di-effect-core', 'di-effect-compat'}

    pydantic1_requirements, pydantic2_requirements = module._collect_requirements(  # noqa: SLF001
        package_records,
        internal,
        pydantic2_extras_set={'pydantic'},
        pydantic1_exclude_extras_set=set(),
        pydantic2_names=set(),
        pydantic1_exclude_names=set(),
    )

    assert pydantic1_requirements == ['redis>=5', 'structlog>=24', 'psycopg>=3']
    assert pydantic2_requirements == ['pydantic>=2']


def test_collect_profile_requirements_uses_package_catalog_records(tmp_path: Path) -> None:
    package_records = [
        _package_record(
            tmp_path,
            'di-effect-core',
            'di-effect-core',
            {
                'redis': ['redis>=5', 'di-effect-compat>=0.3'],
                'postgres': ['psycopg>=3'],
            },
        ),
        _package_record(
            tmp_path,
            'compat-local',
            'di-effect-compat',
            {
                'redis': ['redis>=5'],
            },
        ),
    ]
    internal = {'di-effect-core', 'di-effect-compat'}
    profile_sets = {
        'cache': {'redis'},
        'db': {'postgres'},
    }
    profile_lookup = module._build_profile_lookup(profile_sets)  # noqa: SLF001

    requirements = module._collect_profile_requirements(  # noqa: SLF001
        package_records,
        internal,
        profile_lookup,
        profile_sets,
    )

    assert requirements == {
        'cache': ['redis>=5'],
        'db': ['psycopg>=3'],
    }


def test_write_outputs_uses_shared_text_helper(
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    output_path = tmp_path / '.config' / 'requirements' / 'requirements-optional-pydantic1.txt'

    exit_code = module._write_outputs(  # noqa: SLF001
        [
            (
                output_path,
                'optional-pydantic1',
                ['redis>=5'],
                ['pydantic<2'],
            )
        ]
    )

    assert exit_code == 0
    assert output_path.read_text(encoding='utf-8') == module._format_requirements(  # noqa: SLF001
        ['redis>=5'],
        'optional-pydantic1',
        constraints=['pydantic<2'],
    )
    assert capsys.readouterr().out.splitlines() == [f'Wrote {output_path}']
