"""Tests for scripts.checks.check_openspec_capability_profiles."""

# ============================================================================
# Imports
# ============================================================================

import runpy
import sys
from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_openspec_capability_profiles as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report_for_profile_alignment_issues(monkeypatch, tmp_path: Path):
    reports = []
    issues = ['openspec/specs/alpha/capability.toml: missing family metadata']
    hint = (
        'update capability.toml files and family metadata so tracked profiles align '
        'with the live capability catalog'
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        rows=[('Profiles', 1), ('Live capabilities', 1)],
        issues=issues,
        hint=hint,
        issue_title='Alignment issues',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_validation_state',
        lambda _root: (
            ['openspec/specs/alpha/capability.toml: missing family metadata'],
            1,
            1,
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
                'OpenSpec capability profiles',
                rows=[('Profiles', 1), ('Live capabilities', 1)],
                issues=issues,
                hint=hint,
                issue_title='Alignment issues',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'OpenSpec capability profiles',
                'report_sections': report_sections,
            },
        )
    ]


def test_main_emits_success_when_profiles_match_live_catalog(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_validation_state', lambda _root: ([], 2, 2))  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == [
        'OpenSpec capability profiles passed: all tracked profiles align with the live capability catalog.'
    ]


def test_main_emits_error_when_catalog_cannot_be_loaded(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_validation_state',
        lambda _root: (_ for _ in ()).throw(
            ValueError('openspec/specs/alpha/spec.md: missing required ## Purpose section text.')
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module.main()

    assert exit_code == 2
    assert messages == [
        'OpenSpec capability profiles error: '
        'openspec/specs/alpha/spec.md: missing required ## Purpose section text.'
    ]


def test_direct_script_loading_bootstraps_repo_root(monkeypatch) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script_path = repo_root / 'scripts' / 'checks' / 'check_openspec_capability_profiles.py'
    original_sys_path = list(sys.path)
    filtered_sys_path = [str(script_path.parent)]
    for entry in original_sys_path:
        if not entry:
            continue
        try:
            if Path(entry).resolve() == repo_root:
                continue
        except OSError:
            pass
        filtered_sys_path.append(entry)
    monkeypatch.setattr(sys, 'path', filtered_sys_path)

    for module_name in (
        'scripts',
        'scripts.checks',
        'scripts.checks.check_openspec_capability_profiles',
    ):
        monkeypatch.delitem(sys.modules, module_name, raising=False)

    namespace = runpy.run_path(str(script_path), run_name='__not_main__')

    assert callable(namespace['main'])
