"""Tests for scripts.run.run_deptry."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.run import run_deptry
from tests._json import write_json_document_file

# ============================================================================
# Helpers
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
    module_name = 'di_effect_{0}'.format(module_suffix) if module_suffix else 'di_effect'
    (package_dir / 'src' / module_name).mkdir(
        parents=True,
        exist_ok=True,
    )
    write_toml_mapping(
        package_dir / 'pyproject.toml',
        {'project': {'name': canonical_name, 'version': '0.1.0'}},
    )
    return package_dir


# ============================================================================
# Tests
# ============================================================================


def test_resolve_changed_package_records_selects_changed_governed_packages(monkeypatch, tmp_path):
    demo_dir = _make_governed_package(tmp_path, 'demo')
    second_dir = _make_governed_package(tmp_path, 'second')
    _make_governed_package(tmp_path, 'ignored')

    monkeypatch.setattr(
        run_deptry,
        'git_changed_files',
        lambda _root, base, head, include_untracked: [
            'packages/demo/src/di_effect_demo/api.py',
            'packages/second/pyproject.toml',
            'packages/ignored/README.md',
            'docs/guide.md',
        ],
    )

    package_records = run_deptry._resolve_changed_package_records(  # noqa: SLF001
        tmp_path,
        base=None,
        head=None,
    )

    assert [package.directory for package in package_records] == [demo_dir, second_dir]


def test_resolve_changed_package_records_uses_full_scan_for_global_trigger(monkeypatch, tmp_path):
    demo_dir = _make_governed_package(tmp_path, 'demo')
    second_dir = _make_governed_package(tmp_path, 'second')

    monkeypatch.setattr(
        run_deptry,
        'git_changed_files',
        lambda _root, base, head, include_untracked: ['.config/tooling/repo/deptry.toml'],
    )

    package_records = run_deptry._resolve_changed_package_records(  # noqa: SLF001
        tmp_path,
        base=None,
        head=None,
    )

    assert [package.directory for package in package_records] == [demo_dir, second_dir]


def test_resolve_requested_package_records_accepts_canonical_name_for_directory_alias(
    tmp_path: Path,
):
    package_dir = _make_governed_package(
        tmp_path,
        'compat-local',
        package_name='di-effect-compat',
    )

    package_records = run_deptry._resolve_requested_package_records(  # noqa: SLF001
        tmp_path,
        ['di-effect-compat'],
    )

    assert package_records is not None
    assert [package.directory for package in package_records] == [package_dir]


def test_build_deptry_command_includes_shared_and_package_specific_args(tmp_path):
    command = run_deptry._build_deptry_command(  # noqa: SLF001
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
    assert '--package-module-name-map' in command
    assert 'pyyaml=yaml' in ' '.join(command)
    assert '--per-rule-ignores' in command
    per_rule_ignores = command[command.index('--per-rule-ignores') + 1]
    for rule, modules in run_deptry.deptry_rule_ignores_for_package('di-effect-tooling').items():
        assert '{0}={1}'.format(rule, '|'.join(modules)) in per_rule_ignores


def test_load_findings_formats_repo_relative_messages(tmp_path):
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

    findings = run_deptry._load_findings(  # noqa: SLF001
        report_path,
        root=root,
        package_dir=package_dir,
    )

    assert findings == [
        'packages/demo/src/di_effect_demo/api.py:4:2: DEP003 yaml is imported but not declared directly'
    ]


def test_audit_package_reports_runtime_errors_without_findings(monkeypatch, tmp_path):
    _make_governed_package(tmp_path, 'demo')
    package = run_deptry._governed_package_records(tmp_path)[0]  # noqa: SLF001

    def _fake_run(*_args, **_kwargs):  # noqa: ANN001
        return SimpleNamespace(returncode=1, stdout='', stderr='deptry crashed')

    monkeypatch.setattr(run_deptry, 'run_command', _fake_run)

    findings, runtime_error = run_deptry._audit_package(  # noqa: SLF001
        executable='deptry',
        root=tmp_path,
        package=package,
        report_root=tmp_path,
    )

    assert findings == []
    assert runtime_error == 'demo: deptry crashed'


def test_audit_package_uses_canonical_package_name_for_directory_alias(monkeypatch, tmp_path):
    _make_governed_package(
        tmp_path,
        'compat-local',
        package_name='di-effect-compat',
    )
    package = run_deptry._governed_package_records(tmp_path)[0]  # noqa: SLF001
    commands = []

    def _fake_rule_ignores(package_name: str):
        if package_name == 'di-effect-compat':
            return {'DEP001': ('duckdb',)}
        return {}

    def _fake_run(command, **kwargs):  # noqa: ANN001
        commands.append((command, kwargs))
        return SimpleNamespace(returncode=1, stdout='', stderr='deptry crashed')

    monkeypatch.setattr(run_deptry, 'deptry_rule_ignores_for_package', _fake_rule_ignores)
    monkeypatch.setattr(run_deptry, 'run_command', _fake_run)

    findings, runtime_error = run_deptry._audit_package(  # noqa: SLF001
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


def test_run_returns_failure_when_findings_are_reported(monkeypatch, tmp_path):
    reports = []
    _make_governed_package(tmp_path, 'demo')
    package = run_deptry._governed_package_records(tmp_path)[0]  # noqa: SLF001

    monkeypatch.setattr(run_deptry, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_deptry, '_resolve_package_records', lambda *_args, **_kwargs: [package])
    monkeypatch.setattr(run_deptry, 'require_executable', lambda *_args, **_kwargs: 'deptry')
    monkeypatch.setattr(
        run_deptry,
        '_audit_package',
        lambda **_kwargs: (['packages/demo/src/di_effect_demo/api.py:1:1: DEP003 bad'], None),
    )
    monkeypatch.setattr(
        run_deptry,
        'emit_check_failure_report',
        lambda title, **kwargs: reports.append((title, kwargs)),
    )

    exit_code = run_deptry._run(  # noqa: SLF001
        SimpleNamespace(package=None, changed_only=False, base=None, head=None)
    )

    assert exit_code == 1
    assert reports == [
        (
            'deptry dependency hygiene',
            {
                'rows': [('Packages', 1), ('Rules', 'DEP001, DEP003, DEP004')],
                'issues': ['packages/demo/src/di_effect_demo/api.py:1:1: DEP003 bad'],
                'hint': (
                    'declare direct runtime dependencies, remove transitive imports, or record '
                    'a bounded package rule waiver in .config/tooling/repo/deptry.toml'
                ),
                'issue_title': 'Dependency findings',
            },
        )
    ]


def test_run_skips_when_no_packages_are_in_scope(monkeypatch, tmp_path):
    events = []

    monkeypatch.setattr(run_deptry, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_deptry, '_resolve_package_records', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(
        run_deptry,
        'emit_check_skip',
        lambda title, **kwargs: events.append((title, kwargs)),
    )

    exit_code = run_deptry._run(  # noqa: SLF001
        SimpleNamespace(package=None, changed_only=True, base=None, head=None)
    )

    assert exit_code == 0
    assert events == [
        (
            'deptry dependency hygiene',
            {'reason': 'no governed package dependency changes in scope'},
        )
    ]


def test_run_returns_metadata_error_exit_code_when_package_catalog_load_fails(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(run_deptry, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_deptry,
        '_resolve_package_records',
        lambda *_args, **_kwargs: None,
    )

    exit_code = run_deptry._run(  # noqa: SLF001
        SimpleNamespace(package=None, changed_only=False, base=None, head=None)
    )

    assert exit_code == run_deptry.PACKAGE_METADATA_ERROR_EXIT_CODE
