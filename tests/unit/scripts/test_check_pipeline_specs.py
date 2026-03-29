"""Tests for scripts.checks.check_pipeline_specs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_pipeline_specs as module

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_when_specs_validate(monkeypatch, tmp_path: Path) -> None:
    messages = []
    fake_specs = (('orders', object()), ('inventory', object()))

    monkeypatch.setattr(module, '_bootstrap', lambda: tmp_path)
    monkeypatch.setattr('di_effect_tooling.repo.pythonpath.apply_sys_path', lambda root: None)
    monkeypatch.setattr(module, '_collect_specs', lambda base_dir: fake_specs)
    monkeypatch.setattr(module, '_validate_specs', lambda specs: (True, ()))
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Pipeline specs passed: validated under strict profile (2 spec(s)).']


def test_run_emits_failure_report_when_specs_have_errors(monkeypatch, tmp_path: Path) -> None:
    reports = []
    fake_specs = (('orders', object()),)
    fake_errors = ('orders: [error] missing source config',)

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(module, '_bootstrap', lambda: tmp_path)
    monkeypatch.setattr('di_effect_tooling.repo.pythonpath.apply_sys_path', lambda root: None)
    monkeypatch.setattr(module, '_collect_specs', lambda base_dir: fake_specs)
    monkeypatch.setattr(module, '_validate_specs', lambda specs: (False, fake_errors))
    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            reporting_module.render_check_failure_report(
                'Pipeline specs',
                rows=[
                    ('Profile', 'strict'),
                    ('Specs', 1),
                ],
                issues=['orders: [error] missing source config'],
                hint='update example pipeline specs or policy exceptions to satisfy strict validation',
            ),
            {'level': 'error'},
        )
    ]


def test_run_emits_error_when_builder_collection_fails(monkeypatch, tmp_path: Path) -> None:
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(module, '_bootstrap', lambda: tmp_path)
    monkeypatch.setattr('di_effect_tooling.repo.pythonpath.apply_sys_path', lambda root: None)
    monkeypatch.setattr(
        module,
        '_collect_specs',
        lambda base_dir: (_ for _ in ()).throw(
            ValueError('Unsupported pipeline spec builder mode: unknown')
        ),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Pipeline specs error: Unsupported pipeline spec builder mode: unknown.']
