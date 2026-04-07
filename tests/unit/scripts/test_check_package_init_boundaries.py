"""Tests for scripts.checks.check_package_init_boundaries."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_package_init_boundaries as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


def _package_src(tmp_path: Path) -> Path:
    return tmp_path / 'packages' / 'pkg-demo' / 'src'


def _patch_repo(monkeypatch, tmp_path: Path) -> None:
    src_root = _package_src(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [src_root])  # noqa: SLF001


# ============================================================================
# Tests
# ============================================================================


def test_scan_file_flags_same_package_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / '__init__.py',
        'from pkg_demo.resources.resolver import ResourceResolver\n',
    )

    issues = module._scan_file(path, package_root_name='pkg_demo')  # noqa: SLF001

    assert issues == [(1, module.SAME_PACKAGE_IMPORT_MESSAGE)]  # noqa: SLF001


def test_scan_file_flags_public_definition(tmp_path: Path) -> None:
    path = _write(
        tmp_path / '__init__.py',
        'def main():\n    return 0\n',
    )

    issues = module._scan_file(path, package_root_name='pkg_demo')  # noqa: SLF001

    assert issues == [(1, module.PUBLIC_DEFINITION_MESSAGE)]  # noqa: SLF001


def test_scan_file_flags_module_getattr_and_nonempty_all(tmp_path: Path) -> None:
    path = _write(
        tmp_path / '__init__.py',
        '\n'.join(
            [
                '__all__ = ["resolver"]',
                '',
                'def __getattr__(name):',
                '    return name',
                '',
            ]
        ),
    )

    issues = module._scan_file(path, package_root_name='pkg_demo')  # noqa: SLF001

    assert issues == [
        (1, module.NONEMPTY_ALL_MESSAGE),  # noqa: SLF001
        (3, module.MODULE_GETATTR_MESSAGE),  # noqa: SLF001
    ]


def test_collect_issues_accepts_boundary_only_init(tmp_path: Path, monkeypatch) -> None:
    path = _write(
        _package_src(tmp_path) / 'pkg_demo' / '__init__.py',
        '\n'.join(
            [
                '"""Boundary-only package."""',
                '',
                '__all__ = []',
                '',
                'pytest_plugins = ["pkg_demo.fixtures"]',
                '',
            ]
        ),
    )
    _patch_repo(monkeypatch, tmp_path)

    issues = module._collect_issues(tmp_path, [path.as_posix()])  # noqa: SLF001

    assert issues == []


def test_collect_issues_uses_changed_only_scope(tmp_path: Path, monkeypatch) -> None:
    path = _write(
        _package_src(tmp_path) / 'pkg_demo' / 'resources' / '__init__.py',
        'from pkg_demo.resources.resolver import ResourceResolver\n',
    )
    _patch_repo(monkeypatch, tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda _root, _base, _head: [path.relative_to(tmp_path).as_posix()],  # noqa: SLF001
    )

    issues = module._collect_issues(tmp_path, changed_only=True)  # noqa: SLF001

    assert len(issues) == 1
    assert path.relative_to(tmp_path).as_posix() + ':1:' in issues[0]


def test_main_reports_violations(tmp_path: Path, monkeypatch) -> None:
    path = _write(
        _package_src(tmp_path) / 'pkg_demo' / '__init__.py',
        'def main():\n    return 0\n',
    )
    issues = [
        '{0}:1: {1}'.format(
            path.relative_to(tmp_path).as_posix(),
            module.PUBLIC_DEFINITION_MESSAGE,
        )
    ]
    hint = 'use concrete module imports; keep package __init__.py files boundary-only'
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        issues=issues,
        hint=hint,
    )
    _patch_repo(monkeypatch, tmp_path)
    reports = []
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main([path.as_posix()])

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Package init boundary',
                issues=issues,
                hint=hint,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Package init boundary',
                'report_sections': report_sections,
            },
        )
    ]


def test_main_emits_success_when_package_init_is_boundary_only(tmp_path: Path, monkeypatch) -> None:
    path = _write(
        _package_src(tmp_path) / 'pkg_demo' / '__init__.py',
        '\n'.join(
            [
                '"""Boundary-only package."""',
                '',
                '__all__ = []',
                '',
            ]
        )
        + '\n',
    )
    _patch_repo(monkeypatch, tmp_path)
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main([path.as_posix()])

    assert exit_code == 0
    assert messages == ['Package init boundary passed.']
