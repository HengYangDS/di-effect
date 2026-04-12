"""Tests for scripts.checks.check_package_data_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_package_data_layout as check

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str = '') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _write_pyproject(tmp_path: Path, package_name: str, module_name: str, include: str) -> None:
    _write(
        tmp_path / 'packages' / package_name / 'pyproject.toml',
        '\n'.join(
            [
                '[tool.hatch.build.targets.wheel]',
                'include = ["{0}"]'.format(include),
                'sources = ["src"]',
                '',
                '[project]',
                'name = "{0}"'.format(module_name),
                'version = "0.0.0"',
            ]
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_noncanonical_storage_dir(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'resources' / 'mcp.json',
        '{}\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('must be named "pkgdata"' in issue for issue in issues)


def test_collect_issues_flags_non_pkgdata_static_file(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'agents' / 'README.md',
        '# docs\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('Static package payload must live under "pkgdata"' in issue for issue in issues)


def test_collect_issues_allows_root_py_typed_marker(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'py.typed', '')
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_allows_partial_py_typed_marker(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'py.typed', 'partial\n')
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_flags_non_marker_py_typed_content(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'py.typed', 'VALUE = 1\n')
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('must be empty or contain only "partial"' in issue for issue in issues)


def test_collect_issues_flags_non_utf8_py_typed_marker(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    path = tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'py.typed'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'\xff\xfe')
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('must be UTF-8 text' in issue for issue in issues)


def test_collect_issues_ignores_untracked_static_file_noise(tmp_path: Path, monkeypatch):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'agents' / 'README.md',
        '# docs\n',
    )
    _write(tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'py.typed', '')
    monkeypatch.setattr(
        check,
        '_tracked_repo_relpaths',
        lambda _root, pathspecs=None: {'packages/pkg-a/src/di_effect_pkg_a/py.typed'},
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_allows_code_only_resources_module(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'resources' / '__init__.py',
        '',
    )
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'resources' / 'api.py',
        'VALUE = 1\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_flags_python_module_inside_pkgdata(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'pkgdata' / 'logic.py',
        'VALUE = 1\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('must not contain Python modules' in issue for issue in issues)


def test_collect_issues_allows_static_payload_inside_pkgdata(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'pkgdata' / 'mcp.json',
        '{}\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_flags_init_module_inside_pkgdata(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/di_effect_pkg_a')
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'pkgdata' / '__init__.py',
        '',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('must not contain Python modules' in issue for issue in issues)


def test_collect_issues_flags_missing_wheel_include_for_pkgdata(tmp_path: Path):
    _write_pyproject(tmp_path, 'pkg-a', 'di-effect-pkg-a', '/src/other_module')
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'pkgdata' / 'mcp.json',
        '{}\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('Wheel include must cover pkgdata module path' in issue for issue in issues)


def test_resolve_manifest_package_dirs_uses_changed_scope(monkeypatch, tmp_path: Path):
    monkeypatch.setenv(check.CHANGED_FILES_MANIFEST_ENV, 'manifest.txt')
    package_dir = tmp_path / 'packages' / 'pkg-a'
    package_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        check,
        'git_changed_files',
        lambda _root, base, head: ['packages/pkg-a/src/di_effect_pkg_a/pkgdata/file.json'],
    )

    result = check._resolve_manifest_package_dirs(tmp_path)  # noqa: SLF001

    assert result == {package_dir}


def test_main_emits_failure_report_for_package_data_layout_issues(monkeypatch, tmp_path: Path):
    reports = []
    issues = [
        'Static package payload must live under "pkgdata": '
        'packages/pkg-a/src/di_effect_pkg_a/resources/mcp.json'
    ]
    hint = (
        'use packages/*/src/di_effect_*/pkgdata for packaged static files and '
        'keep business logic outside pkgdata'
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        issues=issues,
        hint=hint,
    )

    monkeypatch.setattr(check, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(check, '_resolve_manifest_package_dirs', lambda _root: None)  # noqa: SLF001
    monkeypatch.setattr(
        check,
        '_collect_issues',
        lambda _root, packages=None: [  # noqa: ARG005
            'Static package payload must live under "pkgdata": packages/pkg-a/src/di_effect_pkg_a/resources/mcp.json'
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Package data layout',
                issues=issues,
                hint=hint,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Package data layout',
                'report_sections': report_sections,
            },
        )
    ]


def test_main_emits_success_when_package_data_layout_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(check, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(check, '_resolve_manifest_package_dirs', lambda _root: None)  # noqa: SLF001
    monkeypatch.setattr(
        check,
        '_collect_issues',
        lambda _root, packages=None: [],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check.main()

    assert exit_code == 0
    assert messages == ['Package data layout passed.']


def test_main_emits_error_when_package_metadata_is_invalid(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(check, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(check, '_resolve_manifest_package_dirs', lambda _root: None)  # noqa: SLF001
    monkeypatch.setattr(
        check,
        '_collect_issues',
        lambda _root, packages=None: (_ for _ in ()).throw(  # noqa: ARG005
            ValueError('packages/pkg-a/pyproject.toml: missing project.name')
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = check.main()

    assert exit_code == 2
<<<<<<< HEAD
    assert messages == ['Package data layout error: packages/pkg-a/pyproject.toml: missing project.name.']
||||||| a4a8a6a8c
=======
    assert messages == [
        'Package data layout error: packages/pkg-a/pyproject.toml: missing project.name.'
    ]
>>>>>>> dev
