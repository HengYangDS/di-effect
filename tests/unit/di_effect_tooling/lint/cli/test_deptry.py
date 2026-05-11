"""Tests for the deptry package CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.lint.cli.deptry as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._json import write_json_document_file
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Private Helpers
# ============================================================================


def _make_governed_package(
    root: Path,
    directory_name: str,
    *,
    package_name: str = '',
) -> Path:
    """Create one minimal governed package tree for deptry tests."""
    canonical_name = package_name or directory_name
    package_dir = root / 'packages' / directory_name
    module_suffix = canonical_name.replace('di-effect-', '').replace('-', '_')
    module_name = f'di_effect_{module_suffix}' if module_suffix else 'di_effect'
    (package_dir / 'src' / module_name).mkdir(
        parents=True,
        exist_ok=True,
    )
    write_toml_mapping(
        package_dir / 'pyproject.toml',
        {'project': {'name': canonical_name, 'version': '0.1.0'}},
    )
    return package_dir


def _option_values(command: List[str], option: str) -> Tuple[str, ...]:
    """Return all values that follow one repeated command-line option."""
    values = []
    for index, token in enumerate(command[:-1]):
        if token == option:
            values.append(str(command[index + 1]))
    return tuple(values)


# ============================================================================
# Tests
# ============================================================================


def test_resolve_changed_package_records_selects_changed_governed_packages(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    demo_dir = _make_governed_package(tmp_path, 'demo')
    second_dir = _make_governed_package(tmp_path, 'second')
    _make_governed_package(tmp_path, 'ignored')

    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda _root, base, head, include_untracked: [
            'packages/demo/src/di_effect_demo/api.py',
            'packages/second/pyproject.toml',
            'packages/ignored/README.md',
            'docs/guide.md',
        ],
    )

    package_records = module._resolve_changed_package_records(  # noqa: SLF001
        tmp_path,
        base=None,
        head=None,
    )

    assert [package.directory for package in package_records] == [demo_dir, second_dir]


def test_resolve_changed_package_records_uses_full_scan_for_global_trigger(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    demo_dir = _make_governed_package(tmp_path, 'demo')
    second_dir = _make_governed_package(tmp_path, 'second')

    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda _root, base, head, include_untracked: ['.config/tooling/repo/deptry.toml'],
    )

    package_records = module._resolve_changed_package_records(  # noqa: SLF001
        tmp_path,
        base=None,
        head=None,
    )

    assert [package.directory for package in package_records] == [demo_dir, second_dir]


def test_resolve_requested_package_records_accepts_canonical_name_for_directory_alias(
    tmp_path: Path,
) -> None:
    package_dir = _make_governed_package(
        tmp_path,
        'compat-local',
        package_name='di-effect-compat',
    )

    package_records = module._resolve_requested_package_records(  # noqa: SLF001
        tmp_path,
        ['di-effect-compat'],
    )

    assert package_records is not None
    assert [package.directory for package in package_records] == [package_dir]


def test_build_deptry_command_includes_shared_and_package_specific_args(
    tmp_path: Path,
) -> None:
    command = module.build_deptry_command(
        executable='deptry',
        package_name='di-effect-tooling',
        report_path=tmp_path / 'report.json',
    )

    assert command[:7] == [
        'deptry',
        'src',
        '--config',
        'pyproject.toml',
        '--no-ansi',
        '--json-output',
        str(tmp_path / 'report.json'),
    ]
    assert '--ignore-notebooks' in command
    assert '--ignore' in command
    assert 'DEP002,DEP005' in command
    assert '--known-first-party' in command
    assert command.count('--known-first-party') == 2
    assert _option_values(command, '--known-first-party') == ('examples', 'repo_path_bootstrap')
    assert '--package-module-name-map' in command
    assert 'pyyaml=yaml' in ' '.join(command)
    assert '--per-rule-ignores' in command
    assert (
        command[command.index('--per-rule-ignores') + 1]
        == 'DEP001=duckdb|pyan,DEP003=duckdb|grimp|myst_parser|packaging|pre_commit'
    )


def test_load_findings_formats_repo_relative_messages(tmp_path: Path) -> None:
    root = tmp_path
    package_dir = _make_governed_package(root, 'demo')
    report_path = tmp_path / 'deptry.json'
    write_json_document_file(
        report_path,
        [
            {
                'error': {
                    'code': 'DEP003',
                    'message': 'yaml is imported but not declared directly',
                },
                'location': {
                    'file': 'src/di_effect_demo/api.py',
                    'line': 4,
                    'column': 2,
                },
            }
        ],
        indent=None,
    )

    findings = module._load_findings(  # noqa: SLF001
        report_path,
        root=root,
        package_dir=package_dir,
    )

    assert findings == [
        'packages/demo/src/di_effect_demo/api.py:4:2: DEP003 yaml is imported but not declared directly'
    ]


def test_audit_package_reports_runtime_errors_without_findings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _make_governed_package(tmp_path, 'demo')
    package = module._governed_package_records(tmp_path)[0]  # noqa: SLF001

    def _fake_run(*_args: object, **_kwargs: object) -> object:  # noqa: ANN001
        return command_result(returncode=1, stderr='deptry crashed')

    monkeypatch.setattr(module, 'run_command', _fake_run)

    findings, runtime_error = module._audit_package(  # noqa: SLF001
        executable='deptry',
        root=tmp_path,
        package=package,
        report_root=tmp_path,
    )

    assert findings == []
    assert runtime_error == 'demo: deptry crashed'


def test_audit_package_uses_canonical_package_name_for_directory_alias(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _make_governed_package(
        tmp_path,
        'compat-local',
        package_name='di-effect-compat',
    )
    package = module._governed_package_records(tmp_path)[0]  # noqa: SLF001
    commands = []

    def _fake_rule_ignores(package_name: str) -> Dict[str, Tuple[str, ...]]:
        if package_name == 'di-effect-compat':
            return {'DEP001': ('duckdb',)}
        return {}

    def _fake_run(command: object, **kwargs: object) -> object:  # noqa: ANN001
        commands.append((command, kwargs))
        return command_result(returncode=1, stderr='deptry crashed')

    monkeypatch.setattr(module, 'deptry_rule_ignores_for_package', _fake_rule_ignores)
    monkeypatch.setattr(module, 'run_command', _fake_run)

    findings, runtime_error = module._audit_package(  # noqa: SLF001
        executable='deptry',
        root=tmp_path,
        package=package,
        report_root=tmp_path,
    )

    assert findings == []
    assert runtime_error == 'di-effect-compat: deptry crashed'
    assert len(commands) == 1
    assert '--per-rule-ignores' in commands[0][0]
    per_rule_ignores = commands[0][0][commands[0][0].index('--per-rule-ignores') + 1]
    assert per_rule_ignores == 'DEP001=duckdb'
    assert commands[0][1]['cwd'] == package.directory


def test_run_returns_failure_when_findings_are_reported(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = []
    _make_governed_package(tmp_path, 'demo')
    package = module._governed_package_records(tmp_path)[0]  # noqa: SLF001

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_package_records', lambda *_args, **_kwargs: [package])
    monkeypatch.setattr(module, 'require_executable', lambda *_args, **_kwargs: 'deptry')
    monkeypatch.setattr(
        module,
        '_audit_package',
        lambda **_kwargs: (['packages/demo/src/di_effect_demo/api.py:1:1: DEP003 bad'], None),
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.run(TestNamespace(package=None, changed_only=False, base=None, head=None))

    assert exit_code == 1
    rows = [('Packages', 1), ('Rules', 'DEP001, DEP003, DEP004')]
    issues = ['packages/demo/src/di_effect_demo/api.py:1:1: DEP003 bad']
    hint = (
        'declare direct runtime dependencies, classify repo-local first-party modules, '
        'or remove transitive imports'
    )
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'deptry dependency hygiene',
        rows=rows,
        issues=issues,
        hint=hint,
        issue_title='Dependency findings',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'deptry dependency hygiene'


def test_run_skips_when_no_packages_are_in_scope(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    events = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_package_records', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda title, **kwargs: events.append((title, kwargs)),
    )

    exit_code = module.run(TestNamespace(package=None, changed_only=True, base=None, head=None))

    assert exit_code == 0
    assert events == [
        (
            'deptry dependency hygiene',
            {'reason': 'no governed package dependency changes in scope'},
        )
    ]


def test_run_returns_metadata_error_exit_code_when_package_catalog_load_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_resolve_package_records',
        lambda *_args, **_kwargs: None,
    )

    exit_code = module.run(TestNamespace(package=None, changed_only=False, base=None, head=None))

    assert exit_code == module.PACKAGE_METADATA_ERROR_EXIT_CODE
