"""Tests for scripts.checks.check_package_import_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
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


def test_main_emits_failure_report_for_missing_contract_rows(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_iter_package_dirs',
        lambda _root: [tmp_path / 'packages' / 'di-effect-cli'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda _package_dir: ('di-effect-cli', [], [], [], True),
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Package import contract',
                issues=['missing assembly dependency contract row: di-effect-cli'],
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_main_emits_failure_report_for_import_contract_violations(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_iter_package_dirs',
        lambda _root: [tmp_path / 'packages' / 'di-effect-core'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda _package_dir: (
            'di-effect-core',
            ['di-effect-data'],
            ['di-effect-data'],
            [],
            False,
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Package import contract',
                issues=[
                    'di-effect-core: missing declarations: di-effect-data',
                    'di-effect-core: imported packages not allowed by assembly dependency contracts: di-effect-data',
                ],
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_main_emits_notice_and_success_for_unused_internal_deps(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_iter_package_dirs',
        lambda _root: [tmp_path / 'packages' / 'di-effect-cli'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_package_import_contract_report',
        lambda _package_dir: ('di-effect-cli', [], [], ['di-effect-tooling'], False),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == [
        'Package import contract notice: unused declared internal dependencies: di-effect-cli -> di-effect-tooling.',
        'Package import contract passed.',
    ]
