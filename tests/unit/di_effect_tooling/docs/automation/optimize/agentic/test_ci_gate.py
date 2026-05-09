"""Tests for the agentic Mermaid CI gate package runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.automation.optimize.agentic.ci_gate as module
from tests._factories import capture_run_local_prepared_command
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app

# ============================================================================
# Tests
# ============================================================================


def test_resolve_diff_refs_prefers_explicit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('CI_MERGE_REQUEST_DIFF_BASE_SHA', 'env-base')
    monkeypatch.setenv('CI_COMMIT_SHA', 'env-head')
    base, head = module._resolve_diff_refs(  # noqa: SLF001
        base='explicit-base',
        head='explicit-head',
    )
    assert base == 'explicit-base'
    assert head == 'explicit-head'


def test_resolve_diff_refs_uses_ci_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('CI_MERGE_REQUEST_DIFF_BASE_SHA', 'mr-base')
    monkeypatch.setenv('CI_COMMIT_SHA', 'commit-head')
    base, head = module._resolve_diff_refs(  # noqa: SLF001
        base=None,
        head=None,
    )
    assert base == 'mr-base'
    assert head == 'commit-head'


def test_select_scope_paths_filters_supported_markdown_scope(tmp_path: Path) -> None:
    root = tmp_path
    docs_file = root / 'docs' / 'a.md'
    examples_file = root / 'examples' / 'b.md'
    readme_file = root / 'README.md'
    outside_file = root / 'src' / 'c.md'
    txt_file = root / 'docs' / 'ignore.txt'
    for path in [docs_file, examples_file, readme_file, outside_file, txt_file]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('content\n', encoding='utf-8')

    selected = module._select_scope_paths(  # noqa: SLF001
        root=root,
        candidates=[docs_file, examples_file, readme_file, outside_file, txt_file, docs_file],
    )
    assert selected == ['README.md', 'docs/a.md', 'examples/b.md']


def test_build_pipeline_command_has_fast_gate_flags() -> None:
    command = module._build_pipeline_command(  # noqa: SLF001
        compare_root=Path(),
        compare_cache=True,
        max_warnings=0,
        max_workflow_seconds=2.5,
        run_workflow=True,
        workflow_skip_likec4=True,
        scope=['docs/a.md'],
    )
    assert command[:4] == ['di-effect', 'docs', 'mermaid', 'pipeline']
    assert '--run-workflow' in command
    assert '--workflow-skip-likec4' in command
    assert '--fail-on-pending' in command
    assert '--compare-cache' in command
    assert '--max-workflow-seconds' in command
    assert '2.5' in command
    assert 'docs/a.md' in command


def test_resolve_workflow_threshold_prefers_explicit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('CI', 'true')
    monkeypatch.setenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', '1.0')
    value, source = module._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=3.0,
        compare_cache=True,
        history_samples=[1.0, 1.1, 1.2, 1.3, 1.4],
    )
    assert value == 3.0
    assert source == 'cli'


def test_resolve_workflow_threshold_uses_ci_default_when_cache_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', raising=False)
    value, source = module._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[],
    )
    assert value == 6.0
    assert source == 'default'


def test_resolve_workflow_threshold_skips_when_not_ci(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('CI', raising=False)
    value, source = module._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[1.0, 1.1, 1.2, 1.3, 1.4],
    )
    assert value is None
    assert source == 'disabled_non_ci'


def test_resolve_workflow_threshold_uses_adaptive_history(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('CI', 'true')
    monkeypatch.delenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_WINDOW', raising=False)
    monkeypatch.delenv('DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO', raising=False)
    value, source = module._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[7.0, 7.1, 7.2, 7.3, 7.4],
    )
    assert value is not None
    assert value > 6.0
    assert source == 'adaptive_history'


def test_resolve_workflow_threshold_prefers_env_over_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('CI', 'true')
    monkeypatch.setenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', '4.2')
    value, source = module._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[7.0, 7.1, 7.2, 7.3, 7.4],
    )
    assert value == 4.2
    assert source == 'env'


def test_resolve_workflow_threshold_invalid_env_falls_back_to_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('CI', 'true')
    monkeypatch.setenv('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS', 'bad')
    value, source = module._resolve_workflow_threshold(  # noqa: SLF001
        max_workflow_seconds=None,
        compare_cache=True,
        history_samples=[7.0, 7.1, 7.2, 7.3, 7.4],
    )
    assert value == 6.0
    assert source == 'env_invalid_default'


def test_adaptive_threshold_requires_min_samples() -> None:
    value = module._adaptive_threshold([1.0, 1.1, 1.2, 1.3])  # noqa: SLF001
    assert value is None


def test_adaptive_threshold_clamps_to_max(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES', '5')
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS', '8')
    value = module._adaptive_threshold(  # noqa: SLF001
        [10.0, 11.0, 12.0, 13.0, 14.0],
    )
    assert value == 8.0


def test_adaptive_threshold_winsorizes_outliers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES', '5')
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_WINDOW', '5')
    monkeypatch.setenv('DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO', '0.2')
    value = module._adaptive_threshold(  # noqa: SLF001
        [1.0, 1.0, 1.0, 1.0, 100.0],
    )
    assert value == 6.0


def test_record_workflow_history_appends_and_caps(tmp_path: Path) -> None:
    history_path = tmp_path / 'workflow_seconds_history.json'
    report_path = tmp_path / 'agentic_pipeline_report.json'
    report_path.write_text(
        ('{"summary":{"durations":{"workflow_seconds":1.234}}}'),
        encoding='utf-8',
    )
    module._write_workflow_history(  # noqa: SLF001
        history_path,
        [float(i) for i in range(70)],
    )
    module._record_workflow_history(  # noqa: SLF001
        history_path=history_path,
        pipeline_report_path=report_path,
    )
    samples = module._read_workflow_history(history_path)  # noqa: SLF001
    assert len(samples) == 60
    assert samples[-1] == 1.234


def test_record_workflow_history_respects_history_limit_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    history_path = tmp_path / 'workflow_seconds_history.json'
    report_path = tmp_path / 'agentic_pipeline_report.json'
    report_path.write_text(
        '{"summary":{"durations":{"workflow_seconds":2.5}}}',
        encoding='utf-8',
    )
    module._write_workflow_history(  # noqa: SLF001
        history_path,
        [float(i) for i in range(10)],
    )
    monkeypatch.setenv('DI_EFFECT_MERMAID_HISTORY_LIMIT', '8')
    module._record_workflow_history(  # noqa: SLF001
        history_path=history_path,
        pipeline_report_path=report_path,
    )
    samples = module._read_workflow_history(history_path)  # noqa: SLF001
    assert len(samples) == 8
    assert samples[-1] == 2.5


def test_command_dispatches_to_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(captured),
    )

    code = module.command(
        ctx=TestNamespace(args=[]),
        compare_root='.',
        compare_cache=False,
        max_warnings=2,
        max_workflow_seconds=3.5,
        run_workflow=False,
        workflow_skip_likec4=False,
        base='base-sha',
        head='head-sha',
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        paths=[Path('docs/a.md')],
    )

    assert code == 17
    assert captured['command_locals']['paths'] == [Path('docs/a.md')]
    assert captured['command_locals']['max_workflow_seconds'] == 3.5
    assert captured['kwargs']['runner'] is module.run
    assert captured['kwargs']['script_path'] == Path(module.__file__).resolve()


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_cli_smoke_uses_runtime_only_context_parameter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'run', lambda args: 0)
    result = CliRunner().invoke(module.app, ['run'])
    assert result.exit_code == 0
