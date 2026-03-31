"""Tests for scripts.checks.check_var_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_var_layout as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report_for_unexpected_var_entries(monkeypatch, tmp_path: Path):
    reports = []
    var_root = tmp_path / 'var'
    canonical_name = sorted(module.VAR_CANONICAL_DIRS)[0]
    var_root.mkdir()
    (var_root / canonical_name).write_text('', encoding='utf-8')
    (var_root / 'alpha').mkdir()
    (var_root / 'zeta').mkdir()

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    expected_issues = sorted(
        [
            'var/{0}'.format(canonical_name),
            'var/alpha',
            'var/zeta',
        ]
    )
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Var layout',
        issues=expected_issues,
        hint='use RUN-50 to normalize the var/ layout',
        issue_title='Unexpected entries',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Var layout'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_var_layout_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    (tmp_path / 'var').mkdir()

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Var layout passed.']
