"""Tests for scripts.generate.generate_dev_requirements."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.generate import generate_dev_requirements as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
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
    write_toml_mapping_text_file(pyproject_path, '[project]\nname = "{0}"\n'.format(name))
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


def test_build_requirements_uses_package_catalog_records(monkeypatch, tmp_path: Path) -> None:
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
