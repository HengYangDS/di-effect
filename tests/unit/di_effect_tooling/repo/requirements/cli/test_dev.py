"""Tests for di_effect_tooling.repo.requirements.cli.dev."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import pytest

import di_effect_tooling.repo.requirements.cli.dev as module
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _package_record(
    root: Path,
    directory_name: str,
    name: str,
    dependencies: List[str],
) -> PackageRecord:
    """Return one tracked package record with dependencies."""
    pyproject_path = root / 'packages' / directory_name / 'pyproject.toml'
    pyproject_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(pyproject_path, f'[project]\nname = "{name}"\n')
    project = {
        'name': name,
        'dependencies': dependencies,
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


def test_build_requirements_uses_package_catalog_records(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        ['requests>=2', 'di-effect-compat>=0.3'],
    )
    compat_package = _package_record(
        tmp_path,
        'compat-local',
        'di-effect-compat',
        ['urllib3>=2'],
    )
    monkeypatch.setattr(
        module,
        'collect_package_records_or_raise',
        lambda *, root: [core_package, compat_package],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_dev_requirements',
        lambda _root: ['pytest>=8', 'di-effect-core>=0.3'],
    )  # noqa: SLF001

    package_requirements, tooling_requirements = module._build_requirements(  # noqa: SLF001
        tmp_path,
        include_internal=False,
    )

    assert package_requirements == ['requests>=2', 'urllib3>=2']
    assert tooling_requirements == ['pytest>=8']


def test_run_writes_output_via_shared_text_helper(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    output_path = tmp_path / '.config' / 'requirements' / 'requirements-dev.txt'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_build_requirements',
        lambda _root, _include_internal: (['attrs>=24'], ['pytest>=8']),
    )  # noqa: SLF001

    code = module._run(  # noqa: SLF001
        TestNamespace(
            output='.config/requirements/requirements-dev.txt',
            check=False,
            include_internal=False,
        )
    )

    assert code == 0
    assert output_path.read_text(encoding='utf-8') == module._format_requirements(  # noqa: SLF001
        ['attrs>=24'],
        ['pytest>=8'],
    )
    assert capsys.readouterr().out.splitlines() == [f'Wrote {output_path}']
