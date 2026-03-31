"""Tests for scripts.run.run_deptry."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_deptry

# ============================================================================
# Helpers
# ============================================================================


def _make_governed_package(root: Path, package_name: str) -> Path:
    """Create one minimal governed package tree for deptry tests."""
    package_dir = root / 'packages' / package_name
    (package_dir / 'src' / ('di_effect_' + package_name.replace('-', '_'))).mkdir(
        parents=True,
        exist_ok=True,
    )
    (package_dir / 'pyproject.toml').write_text('[project]\nname = "demo"\n', encoding='utf-8')
    return package_dir


# ============================================================================
# Tests
# ============================================================================


def test_resolve_changed_package_dirs_selects_changed_governed_packages(monkeypatch, tmp_path):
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

    package_dirs = run_deptry._resolve_changed_package_dirs(  # noqa: SLF001
        tmp_path,
        base=None,
        head=None,
    )

    assert package_dirs == [demo_dir, second_dir]


def test_resolve_changed_package_dirs_uses_full_scan_for_global_trigger(monkeypatch, tmp_path):
    demo_dir = _make_governed_package(tmp_path, 'demo')
    second_dir = _make_governed_package(tmp_path, 'second')

    monkeypatch.setattr(
        run_deptry,
        'git_changed_files',
        lambda _root, base, head, include_untracked: ['.config/tooling/repo/deptry.toml'],
    )

    package_dirs = run_deptry._resolve_changed_package_dirs(  # noqa: SLF001
        tmp_path,
        base=None,
        head=None,
    )

    assert package_dirs == [demo_dir, second_dir]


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
    assert 'DEP001=duckdb' in command


def test_load_findings_formats_repo_relative_messages(tmp_path):
    root = tmp_path
    package_dir = _make_governed_package(root, 'demo')
    report_path = tmp_path / 'deptry.json'
    report_path.write_text(
        json.dumps(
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
            ]
        )
        + '\n',
        encoding='utf-8',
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
    package_dir = _make_governed_package(tmp_path, 'demo')

    def _fake_run(*_args, **_kwargs):  # noqa: ANN001
        return SimpleNamespace(returncode=1, stdout='', stderr='deptry crashed')

    monkeypatch.setattr(run_deptry, 'run_command', _fake_run)

    findings, runtime_error = run_deptry._audit_package(  # noqa: SLF001
        executable='deptry',
        root=tmp_path,
        package_dir=package_dir,
        report_root=tmp_path,
    )

    assert findings == []
    assert runtime_error == 'demo: deptry crashed'


def test_run_returns_failure_when_findings_are_reported(monkeypatch, tmp_path):
    reports = []
    package_dir = _make_governed_package(tmp_path, 'demo')

    monkeypatch.setattr(run_deptry, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_deptry, '_resolve_package_dirs', lambda *_args, **_kwargs: [package_dir]
    )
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
    monkeypatch.setattr(run_deptry, '_resolve_package_dirs', lambda *_args, **_kwargs: [])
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
