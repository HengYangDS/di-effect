"""Tests for the docs auto-optimization script wrapper."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.automation.optimize.__main__ as optimize_main
from di_effect_tooling.docs.automation.optimize.options import AutoOptimizationOptions
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    ctx = TestNamespace()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['kwargs'] = dict(kwargs)
        return TestNamespace(**kwargs)

    def _fake_run(args: object) -> int:
        calls['args'] = args
        return 17

    monkeypatch.setattr(optimize_main, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(optimize_main, '_run', _fake_run)

    code = optimize_main.run(
        ctx=ctx,
        apply=False,
        checks=False,
        lint_checks=False,
        optimize_markdown=False,
        optimize_mermaid=True,
        run_workflow=True,
        workflow_skip_likec4=True,
        compare_cache=True,
        max_warnings=1,
        max_workflow_seconds=12.5,
        base='HEAD~1',
        head='HEAD',
        fallback_full_scope=True,
        fail_on_unfixed=True,
        report_path='var/reports/docs-optimize.json',
        config_path='tooling.toml',
        config_section='di_effect_tooling.docs.automation.optimize',
        log_json=True,
        paths=[Path('docs/guide.md')],
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['kwargs']['apply'] is False
    assert calls['kwargs']['checks'] is False
    assert calls['kwargs']['lint_checks'] is False
    assert calls['kwargs']['optimize_markdown'] is False
    assert calls['kwargs']['optimize_mermaid'] is True
    assert calls['kwargs']['base'] == 'HEAD~1'
    assert calls['kwargs']['head'] == 'HEAD'
    assert calls['kwargs']['fallback_full_scope'] is True
    assert calls['kwargs']['fail_on_unfixed'] is True
    assert calls['kwargs']['report_path'] == 'var/reports/docs-optimize.json'
    assert calls['kwargs']['paths'] == [Path('docs/guide.md')]
    assert calls['kwargs']['config_path'] == 'tooling.toml'
    assert calls['kwargs']['config_section'] == 'di_effect_tooling.docs.automation.optimize'
    assert calls['kwargs']['log_json'] is True
    assert calls['kwargs']['script_path'] == Path(optimize_main.__file__)
    assert calls['args'].report_path == 'var/reports/docs-optimize.json'


def test_run_delegates_to_package_control_and_emits_messages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}

    monkeypatch.setattr(optimize_main, 'repo_root', lambda: Path('/repo'))

    def _fake_run_auto_optimization(root: object, *, options: object) -> object:
        calls['root'] = root
        calls['options'] = options
        return {
            'exit_code': 2,
            'messages': ['Docs auto optimization scope: 1 file(s).', 'Remaining opportunities: 1'],
        }

    monkeypatch.setattr(optimize_main, 'run_auto_optimization', _fake_run_auto_optimization)
    messages = capture_emit_lines(monkeypatch, optimize_main)

    code = optimize_main._run(  # noqa: SLF001
        TestNamespace(
            apply=True,
            checks=True,
            lint_checks=True,
            optimize_markdown=True,
            optimize_mermaid=True,
            run_workflow=True,
            workflow_skip_likec4=True,
            compare_cache=True,
            max_warnings=0,
            max_workflow_seconds=None,
            base='HEAD~1',
            head='HEAD',
            fallback_full_scope=False,
            fail_on_unfixed=True,
            report_path='var/reports/docs-optimize.json',
            paths=[Path('README.md')],
        )
    )

    assert code == 2
    assert calls == {
        'root': Path('/repo'),
        'options': AutoOptimizationOptions(
            paths=(Path('README.md'),),
            base='HEAD~1',
            head='HEAD',
            apply=True,
            checks=True,
            lint_checks=True,
            optimize_markdown=True,
            optimize_mermaid=True,
            run_workflow=True,
            workflow_skip_likec4=True,
            compare_cache=True,
            max_warnings=0,
            max_workflow_seconds=None,
            fallback_full_scope=False,
            fail_on_unfixed=True,
            report_path='var/reports/docs-optimize.json',
        ),
    }
    assert messages == ['Docs auto optimization scope: 1 file(s).', 'Remaining opportunities: 1']


def test_cli_defaults_report_path_to_runtime_default(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_run(args: object) -> int:
        captured['report_path'] = args.report_path
        return 0

    monkeypatch.setattr(optimize_main, '_run', _fake_run)
    monkeypatch.setattr(
        optimize_main,
        'prepare_cli_args',
        lambda _ctx, **kwargs: TestNamespace(**kwargs),
        raising=False,
    )

    result = CliRunner().invoke(optimize_main.app, [])

    assert result.exit_code == 0
    assert captured['report_path'] == optimize_main.DEFAULT_REPORT_PATH


def test_app_help_renders_without_typer_context_errors() -> None:
    result = invoke_with_stable_terminal(CliRunner(), optimize_main.app, ['--help'])

    assert result.exit_code == 0
    assert result.exception is None
    output = unwrapped_plain_output(result.output)
    assert 'Usage:' in output
    assert 'Run the docs auto optimization cycle.' in output
