"""Tests for scripts.checks.check_package_import_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_package_import_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _seed_package(
    tmp_path: Path, package_name: str, source_text: str, dependencies: str = ''
) -> Path:
    package_dir = tmp_path / 'packages' / package_name
    _write(
        package_dir / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                f'name = "{package_name}"',
                'version = "0.1.0"',
                'dependencies = [' + dependencies + ']',
            ]
        )
        + '\n',
    )
    module_name = package_name.replace('di-effect-', 'di_effect_').replace('-', '_')
    _write(package_dir / 'src' / module_name / '__init__.py', source_text)
    return package_dir


# ============================================================================
# Tests
# ============================================================================


def test_package_import_contract_report_flags_missing_and_unexpected_imports(
    tmp_path: Path, monkeypatch
):
    package_dir = _seed_package(
        tmp_path,
        'di-effect-core',
        'import di_effect_data\n',
        '',
    )
    monkeypatch.setattr(
        module, '_ALLOWED_INTERNAL_DEPENDENCIES', {'di-effect-core': {'di-effect-compat'}}
    )

    package_name, missing, unexpected, unused, missing_contract = (
        module._package_import_contract_report(package_dir)
    )  # noqa: SLF001

    assert package_name == 'di-effect-core'
    assert missing == ['di-effect-data']
    assert unexpected == ['di-effect-data']
    assert unused == []
    assert missing_contract is False


def test_package_import_contract_report_tracks_unused_declared_internal_deps(
    tmp_path: Path, monkeypatch
):
    package_dir = _seed_package(
        tmp_path,
        'di-effect-cli',
        'print("ok")\n',
        '"di-effect-tooling"',
    )
    monkeypatch.setattr(
        module, '_ALLOWED_INTERNAL_DEPENDENCIES', {'di-effect-cli': {'di-effect-tooling'}}
    )

    package_name, missing, unexpected, unused, missing_contract = (
        module._package_import_contract_report(package_dir)
    )  # noqa: SLF001

    assert package_name == 'di-effect-cli'
    assert missing == []
    assert unexpected == []
    assert unused == ['di-effect-tooling']
    assert missing_contract is False


def test_package_import_contract_report_detects_missing_assembly_contract(
    tmp_path: Path, monkeypatch
):
    package_dir = _seed_package(
        tmp_path,
        'di-effect-cli',
        'import di_effect_tooling\n',
        '"di-effect-tooling"',
    )
    monkeypatch.setattr(module, '_ALLOWED_INTERNAL_DEPENDENCIES', {})

    package_name, missing, unexpected, unused, missing_contract = (
        module._package_import_contract_report(package_dir)
    )  # noqa: SLF001

    assert package_name == 'di-effect-cli'
    assert missing == []
    assert unexpected == []
    assert unused == []
    assert missing_contract is True
